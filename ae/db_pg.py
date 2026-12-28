"""
Postgres database access API
============================

see :ref:`database access` for more info and examples.
"""
from typing import Any

import psycopg2                                                     # type: ignore

from ae.db_core import DbBase                                       # type: ignore


__version__ = '0.4.9'


class PostgresDb(DbBase):
    """ an instance of this class represents a Postgres database. """
    param_style = 'pyformat'
    """ for "named" PEP-0249 sql will be adapted to fit Postgres driver "(pyformat)" sql bind-var/parameter syntax """

    def connect(self) -> str:
        """ connect this instance to the Postgres database server, using the credentials provided at instantiation.

        :return:    error message in case of error or empty string if not.
        """
        self.error_message = ""

        connection_params = self.connect_params()
        if 'application_name' not in connection_params and self.main_app and self.main_app.app_name:
            connection_params['application_name'] = self.main_app.app_name

        try:
            connection = psycopg2.connect(**connection_params)

            self.dpo(f"PostgresDb.connect(): connected"
                     f" via api/server {psycopg2.apilevel}/{connection.server_version}"
                     f" with encoding {connection.encoding} for {self}")
            self.conn = connection
        except Exception as ex:             # pylint: disable=broad-exception-caught
            self.error_message = f"PostgresDb-connect() error: {ex} for {self}"
        else:
            self.create_cursor()

        return self.error_message

    def execute_sql(self, sql: str,
                    commit: bool = False, bind_vars: dict[str, Any] | None = None, auto_commit: bool = False) -> str:
        """ execute SQL query or SQL command.

        :param sql:             SQL query or command to execute.
        :param commit:          pass `True` to commit (after INSERT or UPDATE queries).
        :param bind_vars:       dict of bind variables (key=variable name, value=value).
        :param auto_commit:     pass `True` activate auto-commit-mode for this Postgres session.
        :return:                last error message or empty string if no errors occurred.
        """
        if self.conn or not self.connect():
            connection: Any = self.conn
            if auto_commit:
                connection.autocommit = True        # or use: self.conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)

            super().execute_sql(sql, commit=commit, bind_vars=bind_vars)

            if self.error_message and not auto_commit:
                self.dpo("PostgresDb.execute_sql(): automatic rollback after error (connection recycling)")
                connection.rollback()

        return self.error_message
