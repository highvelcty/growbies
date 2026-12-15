from sqlalchemy import Index

from datetime import datetime
from enum import StrEnum
from sqlalchemy import Column, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlmodel import Field, Relationship, text
from typing import List, Optional, TYPE_CHECKING
import logging
import uuid

from .common import BaseTable, BaseTableEngine, SortedTable
from .link import SessionDataPointLink
if TYPE_CHECKING:
    from .session import Session
from growbies.device_protocol.common.read import DataPoint as DeviceDataPoint
from growbies.device_protocol.cmd import ReadDeviceCmd
from growbies.common.utils.types import (DeviceID, TareID)
from growbies.common.utils import timestamp

logger = logging.getLogger(__name__)

class DataPoint(BaseTable, table=True):
    class Key(StrEnum):
        ID = 'id'
        DEVICE_ID = 'device_id'
        TARE_ID = 'tare_id'
        TIMESTAMP = 'timestamp'
        MASS = 'mass'
        TEMPERATURE = 'temperature'
        REF_MASS = 'ref_mass'
        MASS_SENSORS = 'mass_sensors'
        TEMPERATURE_SENSORS = 'temperature_sensors'
        SESSIONS = 'sessions'

    # Composite index
    __table_args__ = (
        Index("ix_datapoint_device_timestamp", Key.DEVICE_ID, Key.TIMESTAMP),
    )

    id: uuid.UUID | None = Field(default_factory=uuid.uuid4, primary_key=True)
    # Foreign keys
    device_id: uuid.UUID = Field(
        sa_column=Column(UUID(as_uuid=True), ForeignKey('device.id', ondelete='CASCADE'),
                         nullable=False)
    )
    tare_id: uuid.UUID = Field(
        sa_column=Column(UUID(as_uuid=True), ForeignKey('tare.id', ondelete='CASCADE'),
                         nullable=False))

    timestamp: datetime = Field(nullable=False)
    mass: float = Field(nullable=False)
    temperature: float = Field(nullable=False)
    ref_mass: float | None = Field(nullable=True)

    # Relationships
    mass_sensors: list['DataPointMassSensor'] = Relationship(
        back_populates='datapoint',
        sa_relationship_kwargs={'order_by': lambda: DataPointMassSensor.idx})
    temperature_sensors: list['DataPointTemperatureSensor'] = Relationship(
        back_populates='datapoint',
        sa_relationship_kwargs={'order_by': lambda: DataPointTemperatureSensor.idx})
    sessions: List['Session'] = Relationship(back_populates='datapoints',
                                             link_model=SessionDataPointLink)

class DataPointMassSensor(BaseTable, table=True):
    class Key(StrEnum):
        ID = 'id'
        DATAPOINT_ID = 'datapoint_id'
        IDX = 'idx'
        TEMPERATURE = 'temperature'
        ERROR = 'error'
        DATAPOINT = 'datapoint'

    # Composite index
    __table_args__ = (
        Index(
            "ix_masssensor_datapoint_idx",
            Key.DATAPOINT_ID,
            Key.IDX,
        ),
    )

    id: uuid.UUID | None = Field(default_factory=uuid.uuid4, primary_key=True)
    datapoint_id: Optional[uuid.UUID] = Field(
        sa_column=Column(UUID(as_uuid=True), ForeignKey('datapoint.id', ondelete='CASCADE'),
                         nullable=False)
    )
    idx: int = Field(nullable=False)
    mass: float = Field(nullable=False)
    error: int | None = Field(nullable=True)
    ref_mass: float | None = Field(nullable=True)

    datapoint: DataPoint | None = Relationship(back_populates='mass_sensors')

class DataPointTemperatureSensor(BaseTable, table=True):
    class Key(StrEnum):
        ID = 'id'
        DATAPOINT_ID = 'datapoint_id'
        IDX = 'idx'
        TEMPERATURE = 'temperature'
        ERROR = 'error'
        DATAPOINT = 'datapoint'

    __table_args__ = (
        Index(
            "ix_tempsensor_datapoint_idx",
            Key.DATAPOINT_ID,
            Key.IDX,
        ),
    )

    id: uuid.UUID | None = Field(default_factory=uuid.uuid4, primary_key=True)
    datapoint_id: uuid.UUID = Field(
        sa_column=Column(UUID(as_uuid=True), ForeignKey('datapoint.id', ondelete='CASCADE'),
                         nullable=False)
    )
    idx: int = Field(nullable=False)
    temperature: float = Field(nullable=False)
    error: int | None = Field(nullable=True)

    datapoint: DataPoint | None = Relationship(back_populates='temperature_sensors')


class DataPoints(SortedTable[DataPoint]):
    sort_key = None

# --- Engine for inserting datapoints ---
class DataPointEngine(BaseTableEngine):
    model_class = DataPoint

    def get_device_datapoints(
            self,
            device_id,
            start_time: Optional[datetime],
            end_time: Optional[datetime],
    ):
        """
        Retrieve datapoint history optimized for plotting.

        Returns:
            (
                datapoint_rows,
                mass_sensor_rows,
                temperature_sensor_rows
            )

        Rows are lightweight SQL result rows, not ORM objects.
        """

        if start_time is None:
            start_time = timestamp.get_utc_dt(0)

        if end_time is None:
            end_time = timestamp.get_utc_dt()

        with self._engine.new_session() as session:

            datapoint_sql = text("""
                SELECT
                    dp.timestamp,
                    dp.mass,
                    dp.temperature,
                    dp.ref_mass,
                    t.values AS tare_values
                FROM datapoint dp
                JOIN tare t
                    ON t.id = dp.tare_id
                WHERE dp.device_id = :device_id
                  AND dp.timestamp >= :start_time
                  AND dp.timestamp <= :end_time
                ORDER BY dp.timestamp
            """)

            datapoint_rows = session.exec(
                datapoint_sql,
                params={
                    "device_id": device_id,
                    "start_time": start_time,
                    "end_time": end_time,
                },
            ).all()

            if not datapoint_rows:
                return [], [], []

            mass_sensor_sql = text("""
                SELECT
                    dp.timestamp,
                    ms.idx,
                    ms.mass,
                    ms.error,
                    ms.ref_mass
                FROM datapointmasssensor ms
                JOIN datapoint dp
                    ON dp.id = ms.datapoint_id
                WHERE dp.device_id = :device_id
                  AND dp.timestamp >= :start_time
                  AND dp.timestamp <= :end_time
                ORDER BY dp.timestamp, ms.idx
            """)

            mass_sensor_rows = session.exec(
                mass_sensor_sql,
                params={
                    "device_id": device_id,
                    "start_time": start_time,
                    "end_time": end_time,
                },
            ).all()

            temperature_sensor_sql = text("""
                SELECT
                    dp.timestamp,
                    ts.idx,
                    ts.temperature,
                    ts.error
                FROM datapointtemperaturesensor ts
                JOIN datapoint dp
                    ON dp.id = ts.datapoint_id
                WHERE dp.device_id = :device_id
                  AND dp.timestamp >= :start_time
                  AND dp.timestamp <= :end_time
                ORDER BY dp.timestamp, ts.idx
            """)

            temperature_sensor_rows = session.exec(
                temperature_sensor_sql,
                params={
                    "device_id": device_id,
                    "start_time": start_time,
                    "end_time": end_time,
                },
            ).all()

            return (
                datapoint_rows,
                mass_sensor_rows,
                temperature_sensor_rows,
            )

    def insert(self, device_id: DeviceID, tare_id: TareID, device_dp: DeviceDataPoint,
               cmd: ReadDeviceCmd | None) -> DataPoint:
        with self._engine.new_session() as session:

            # --- Insert main DataPoint row ---
            dp_row = self.model_class(
                timestamp=device_dp.timestamp,
                device_id=device_id,
                mass=device_dp.mass,
                tare_id=tare_id,
                temperature=device_dp.temperature,
                ref_mass=cmd.ref_mass if cmd and cmd.ref_mass is not None else None,
            )
            session.add(dp_row)
            session.commit()
            session.refresh(dp_row)

            # --- Bulk insert per-sensor mass rows ---
            mass_rows = []
            for idx, mass in enumerate(device_dp.mass_sensors):
                sensor_ref = None
                if cmd and cmd.sensor_ref_mass is not None:
                    # Only assign if list is long enough and element is not None
                    if idx < len(cmd.sensor_ref_mass):
                        sensor_ref = cmd.sensor_ref_mass[idx]

                mass_rows.append(
                    DataPointMassSensor(
                        datapoint_id=dp_row.id,
                        idx=idx,
                        mass=mass,
                        error=device_dp.get_mass_error_at_idx(idx),
                        ref_mass=sensor_ref,
                    )
                )

            session.add_all(mass_rows)

            # --- Bulk insert per-sensor temperature rows ---
            temp_rows = [
                DataPointTemperatureSensor(
                    datapoint_id=dp_row.id,
                    idx=idx,
                    temperature=temp,
                    error=device_dp.get_temperature_error_at_idx(idx),
                )
                for idx, temp in enumerate(device_dp.temperature_sensors)
            ]
            session.add_all(temp_rows)

            session.commit()
            session.refresh(dp_row)
            return dp_row


