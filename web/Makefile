# Growbies Web Application Makefile

# Paths
PROJECT_ROOT := $(abspath ..)
WEB_ROOT := $(CURDIR)

# Python
MANAGE := python manage.py

# Growbies configuration
GROWBIES_CONFIG_DIR ?= $(PROJECT_ROOT)/cfg
export GROWBIES_CONFIG_DIR

.PHONY: help run check migrate makemigrations createsuperuser shell test collectstatic clean

.DEFAULT_GOAL := help

help:
	@echo "Growbies Web Application"
	@echo
	@echo "Available targets:"
	@echo "  run              Run the Django development server"
	@echo "  check            Check the Django project"
	@echo "  migrate          Apply database migrations"
	@echo "  makemigrations   Create database migrations"
	@echo "  createsuperuser  Create a Django admin user"
	@echo "  shell            Open the Django interactive shell"
	@echo "  test             Run Django tests"
	@echo "  collectstatic    Collect static files"
	@echo "  clean            Remove Python cache files"
	@echo "  help             Display this help"

run:
	$(MANAGE) runserver

check:
	$(MANAGE) check

migrate:
	$(MANAGE) migrate

makemigrations:
	$(MANAGE) makemigrations

createsuperuser:
	$(MANAGE) createsuperuser

shell:
	$(MANAGE) shell

test:
	$(MANAGE) test

collectstatic:
	$(MANAGE) collectstatic

clean:
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	find . -type f -name '*.pyc' -delete