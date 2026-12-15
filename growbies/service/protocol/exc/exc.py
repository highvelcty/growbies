__all__ = ['ServiceCmdError', 'NoResultsServiceCmdError', 'MultipleResultsServiceCmdError']

class ServiceCmdError(Exception):
    pass

class NoResultsServiceCmdError(ServiceCmdError):
    pass

class MultipleResultsServiceCmdError(ServiceCmdError):
    pass
