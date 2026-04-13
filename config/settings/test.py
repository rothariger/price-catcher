from .base import *  # noqa

# Settings exclusivos para el test runner: SQLite en memoria, sin depender de MSSQL
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    }
}

DEBUG = False
