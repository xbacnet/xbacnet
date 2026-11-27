"""
XBACnet API Database Models

This module defines data models and validation schemas for all BACnet object types.
It provides structured access to database tables and ensures data consistency.

Author: XBACnet Team
Date: 2024
"""

import copy
import jsonschema
import mysql.connector
from mysql.connector import Error
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from decimal import Decimal
from config import DATABASE_CONFIG
import logging

# Configure logger
logger = logging.getLogger(__name__)

STATE_TEXT_TABLES = {
    'tbl_multi_state_input_objects',
    'tbl_multi_state_output_objects',
    'tbl_multi_state_value_objects',
}


class DuplicateIdentifier(Exception):
    """Raised when a BACnet object_identifier already exists in the same table."""

    def __init__(self, object_identifier):
        self.object_identifier = object_identifier
        super().__init__(f'object_identifier {object_identifier} already exists')

# JSON Schemas for validation
ANALOG_INPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "object_identifier": {"type": "integer", "minimum": 1},
        "object_name": {"type": "string", "minLength": 1, "maxLength": 255},
        "present_value": {"type": "number"},
        "description": {"type": "string", "maxLength": 255},
        "status_flags": {"type": "string", "pattern": "^[01]{4}$"},
        "event_state": {"type": "string", "enum": ["normal", "fault", "offnormal", "highLimit", "lowLimit"]},
        "out_of_service": {"type": "boolean"},
        "units": {"type": "string", "maxLength": 255},
        "cov_increment": {"type": "number", "minimum": 0}
    },
    "required": ["object_identifier", "object_name", "present_value", "status_flags",
                "event_state", "out_of_service", "units"]
}

ANALOG_OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "object_identifier": {"type": "integer", "minimum": 1},
        "object_name": {"type": "string", "minLength": 1, "maxLength": 255},
        "present_value": {"type": "number"},
        "description": {"type": "string", "maxLength": 255},
        "status_flags": {"type": "string", "pattern": "^[01]{4}$"},
        "event_state": {"type": "string", "enum": ["normal", "fault", "offnormal", "highLimit", "lowLimit"]},
        "out_of_service": {"type": "boolean"},
        "units": {"type": "string", "maxLength": 255},
        "relinquish_default": {"type": "number"},
        "current_command_priority": {"type": "integer", "minimum": 1, "maximum": 16},
        "cov_increment": {"type": "number", "minimum": 0}
    },
    "required": ["object_identifier", "object_name", "present_value", "status_flags",
                "event_state", "out_of_service", "units", "relinquish_default"]
}

BINARY_INPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "object_identifier": {"type": "integer", "minimum": 1},
        "object_name": {"type": "string", "minLength": 1, "maxLength": 255},
        "present_value": {"type": "string", "enum": ["active", "inactive"]},
        "description": {"type": "string", "maxLength": 255},
        "status_flags": {"type": "string", "pattern": "^[01]{4}$"},
        "event_state": {"type": "string", "enum": ["normal", "fault", "offnormal"]},
        "out_of_service": {"type": "boolean"},
        "polarity": {"type": "string", "enum": ["normal", "reverse"]}
    },
    "required": ["object_identifier", "object_name", "present_value", "status_flags",
                "event_state", "out_of_service", "polarity"]
}

BINARY_OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "object_identifier": {"type": "integer", "minimum": 1},
        "object_name": {"type": "string", "minLength": 1, "maxLength": 255},
        "present_value": {"type": "string", "enum": ["active", "inactive"]},
        "description": {"type": "string", "maxLength": 255},
        "status_flags": {"type": "string", "pattern": "^[01]{4}$"},
        "event_state": {"type": "string", "enum": ["normal", "fault", "offnormal"]},
        "out_of_service": {"type": "boolean"},
        "polarity": {"type": "string", "enum": ["normal", "reverse"]},
        "relinquish_default": {"type": "string", "enum": ["active", "inactive"]},
        "current_command_priority": {"type": "integer", "minimum": 1, "maximum": 16}
    },
    "required": ["object_identifier", "object_name", "present_value", "status_flags",
                "event_state", "out_of_service", "polarity", "relinquish_default"]
}

BINARY_VALUE_SCHEMA = {
    "type": "object",
    "properties": {
        "object_identifier": {"type": "integer", "minimum": 1},
        "object_name": {"type": "string", "minLength": 1, "maxLength": 255},
        "present_value": {"type": "string", "enum": ["active", "inactive"]},
        "description": {"type": "string", "maxLength": 255},
        "status_flags": {"type": "string", "pattern": "^[01]{4}$"},
        "event_state": {"type": "string", "enum": ["normal", "fault", "offnormal"]},
        "out_of_service": {"type": "boolean"}
    },
    "required": ["object_identifier", "object_name", "present_value", "status_flags",
                "event_state", "out_of_service"]
}

MULTI_STATE_INPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "object_identifier": {"type": "integer", "minimum": 1},
        "object_name": {"type": "string", "minLength": 1, "maxLength": 255},
        "present_value": {"type": "integer", "minimum": 1},
        "description": {"type": "string", "maxLength": 255},
        "status_flags": {"type": "string", "pattern": "^[01]{4}$"},
        "event_state": {"type": "string", "enum": ["normal", "fault", "offnormal"]},
        "out_of_service": {"type": "boolean"},
        "number_of_states": {"type": "integer", "minimum": 1, "maximum": 255},
        "state_text": {"type": "array", "items": {"type": "string"}}
    },
    "required": ["object_identifier", "object_name", "present_value", "status_flags",
                "event_state", "out_of_service", "number_of_states"]
}

MULTI_STATE_OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "object_identifier": {"type": "integer", "minimum": 1},
        "object_name": {"type": "string", "minLength": 1, "maxLength": 255},
        "present_value": {"type": "integer", "minimum": 1},
        "description": {"type": "string", "maxLength": 255},
        "status_flags": {"type": "string", "pattern": "^[01]{4}$"},
        "event_state": {"type": "string", "enum": ["normal", "fault", "offnormal"]},
        "out_of_service": {"type": "boolean"},
        "number_of_states": {"type": "integer", "minimum": 1, "maximum": 255},
        "state_text": {"type": "array", "items": {"type": "string"}},
        "relinquish_default": {"type": "integer", "minimum": 1},
        "current_command_priority": {"type": "integer", "minimum": 1, "maximum": 16}
    },
    "required": ["object_identifier", "object_name", "present_value", "status_flags",
                "event_state", "out_of_service", "number_of_states", "relinquish_default"]
}

# User management schemas
USER_CREATE_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string", "minLength": 1, "maxLength": 128},
        "display_name": {"type": "string", "minLength": 1, "maxLength": 128},
        "email": {"type": "string", "format": "email", "maxLength": 128},
        "password": {"type": "string", "minLength": 6, "maxLength": 128},
        "is_admin": {"type": "boolean"}
    },
    "required": ["name", "display_name", "email", "password"]
}

USER_UPDATE_SCHEMA = {
    "type": "object",
    "properties": {
        "display_name": {"type": "string", "minLength": 1, "maxLength": 128},
        "email": {"type": "string", "format": "email", "maxLength": 128},
        "password": {"type": "string", "minLength": 6, "maxLength": 128},
        "is_admin": {"type": "boolean"}
    }
}

USER_LOGIN_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string", "minLength": 1, "maxLength": 128},
        "password": {"type": "string", "minLength": 1, "maxLength": 128}
    },
    "required": ["name", "password"]
}

USER_LOGOUT_SCHEMA = {
    "type": "object",
    "properties": {
        "user_id": {"type": "integer", "minimum": 1},
        "name": {"type": "string", "minLength": 1, "maxLength": 128},
        "token": {"type": "string", "minLength": 1, "maxLength": 128},
        "uuid": {"type": "string", "minLength": 1, "maxLength": 36}
    }
}

OBJECT_STATUS_TABLES = (
    'tbl_analog_input_objects',
    'tbl_analog_output_objects',
    'tbl_analog_value_objects',
    'tbl_binary_input_objects',
    'tbl_binary_output_objects',
    'tbl_binary_value_objects',
    'tbl_multi_state_input_objects',
    'tbl_multi_state_output_objects',
    'tbl_multi_state_value_objects',
)

ACTIVITY_LABELS = {
    'analog_input': 'analog input',
    'analog_output': 'analog output',
    'analog_value': 'analog value',
    'binary_input': 'binary input',
    'binary_output': 'binary output',
    'binary_value': 'binary value',
    'multi_state_input': 'multi-state input',
    'multi_state_output': 'multi-state output',
    'multi_state_value': 'multi-state value',
    'user': 'user',
}


def summarize_object_status(cursor) -> Dict[str, int]:
    """
    Count BACnet objects by operating status.

    Active objects are in service with a normal event state. Out-of-service
    objects are inactive. In-service faults and every other event state are
    reported separately so the four buckets add up to the object total.
    """
    totals = {'active': 0, 'inactive': 0, 'fault': 0, 'maintenance': 0}
    for table in OBJECT_STATUS_TABLES:
        cursor.execute(
            f"SELECT "
            f"COALESCE(SUM(CASE WHEN out_of_service = 0 AND event_state = 'normal' THEN 1 ELSE 0 END), 0) AS active, "
            f"COALESCE(SUM(CASE WHEN out_of_service <> 0 THEN 1 ELSE 0 END), 0) AS inactive, "
            f"COALESCE(SUM(CASE WHEN out_of_service = 0 AND event_state = 'fault' THEN 1 ELSE 0 END), 0) AS fault, "
            f"COALESCE(SUM(CASE WHEN out_of_service = 0 AND event_state NOT IN ('normal', 'fault') THEN 1 ELSE 0 END), 0) AS maintenance "
            f"FROM {table}"
        )
        row = cursor.fetchone() or {}
        for key in totals:
            totals[key] += int(row.get(key) or 0)
    return totals


class ActivityLog:
    """Persist and read rows in tbl_logs."""

    def write(self, user_id: int, activity_type: str, object_type: str = '', object_name: str = '') -> None:
        """
        Record one activity. Failures are logged and ignored so a missing
        log table cannot break the request that triggered it.
        """
        if not user_id:
            return
        activity = f"{activity_type}|{object_type or ''}|{object_name or ''}"[:256]
        connection = None
        cursor = None
        try:
            connection = mysql.connector.connect(**DATABASE_CONFIG)
            cursor = connection.cursor()
            cursor.execute(
                "INSERT INTO tbl_logs (user_id, utc_date_time, activity) VALUES (%s, %s, %s)",
                (user_id, datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S'), activity)
            )
            connection.commit()
        except Error as e:
            logger.error(f"Error writing activity log: {e}")
            if connection:
                connection.rollback()
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    def recent(self, limit: int = 20) -> List[Dict]:
        """Return the newest activity rows, newest first."""
        connection = None
        cursor = None
        try:
            connection = mysql.connector.connect(**DATABASE_CONFIG)
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT l.utc_date_time, l.activity, u.name AS user_name, u.display_name "
                "FROM tbl_logs l "
                "LEFT JOIN tbl_users u ON u.id = l.user_id "
                "ORDER BY l.id DESC LIMIT %s",
                (limit,)
            )
            rows = []
            for row in cursor.fetchall():
                activity_type, object_type, object_name = _parse_activity(row.get('activity') or '')
                when = row.get('utc_date_time')
                rows.append({
                    'time': when.isoformat() if isinstance(when, datetime) else when,
                    'type': activity_type,
                    'object_type': object_type,
                    'object_name': object_name,
                    'description': _activity_description(activity_type, object_type, object_name),
                    'user': row.get('display_name') or row.get('user_name') or ''
                })
            return rows
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()


def _parse_activity(activity: str):
    activity_type, _, rest = activity.partition('|')
    object_type, _, object_name = rest.partition('|')
    return activity_type or 'INFO', object_type, object_name


def _activity_description(activity_type: str, object_type: str, object_name: str) -> str:
    if activity_type == 'LOGIN':
        return 'User logged in'
    if activity_type == 'LOGOUT':
        return 'User logged out'
    label = ACTIVITY_LABELS.get(object_type, object_type.replace('_', ' ') if object_type else 'object')
    verb = {
        'CREATE': 'Created',
        'UPDATE': 'Updated',
        'DELETE': 'Deleted',
    }.get(activity_type, activity_type.title() or 'Updated')
    if object_name:
        return f"{verb} {label} object: {object_name}"
    return f"{verb} {label} object"

class BaseModel:
    """
    Base model class for all BACnet objects.

    Provides common functionality for database operations and data validation.
    """

    def __init__(self, table_name: str, schema: Dict):
        """
        Initialize base model.

        Args:
            table_name (str): Database table name
            schema (dict): JSON schema for validation
        """
        self.table_name = table_name
        self.schema = copy.deepcopy(schema)
        # Reject fields that are not real columns so they become 400, not SQL 500.
        self.schema['additionalProperties'] = False

    def _get_connection(self):
        """
        Get database connection.

        Returns:
            mysql.connector.connection: Database connection object
        """
        try:
            connection = mysql.connector.connect(**DATABASE_CONFIG)
            return connection
        except Error as e:
            logger.error(f"Error connecting to MySQL database: {e}")
            raise

    def _normalize(self, data: Dict) -> Dict:
        """
        Coerce client values and drop non-columns before schema validation.

        The row id is assigned by the database. Null optionals are omitted so
        they do not fail type checks or get written as unknown columns.
        """
        normalized = dict(data)
        normalized.pop('id', None)
        if isinstance(normalized.get('out_of_service'), int) and normalized['out_of_service'] in (0, 1):
            normalized['out_of_service'] = bool(normalized['out_of_service'])
        known = set(self.schema.get('properties', {}))
        return {
            key: value
            for key, value in normalized.items()
            if value is not None or key not in known
        }

    def _prepare_storage(self, data: Dict) -> Dict:
        """Convert API values into the column types stored in MySQL."""
        prepared = dict(data)
        state_text = prepared.get('state_text')
        if isinstance(state_text, list):
            prepared['state_text'] = ';'.join(str(item) for item in state_text)
        return prepared

    def _serialize_row(self, row: Dict) -> Dict:
        """Convert database values into the JSON types described by the schema."""
        serialized = {}
        for key, value in row.items():
            if isinstance(value, Decimal):
                serialized[key] = float(value)
            elif key == 'out_of_service' and isinstance(value, int):
                serialized[key] = bool(value)
            elif key == 'state_text' and self.table_name in STATE_TEXT_TABLES:
                if isinstance(value, str) and value:
                    serialized[key] = value.split(';')
                else:
                    serialized[key] = None
            else:
                serialized[key] = value
        return serialized

    def validate_data(self, data: Dict) -> Dict:
        """
        Validate a full create payload against the JSON schema.

        Args:
            data (dict): Data to validate

        Returns:
            dict: Validated data ready to insert

        Raises:
            jsonschema.ValidationError: If validation fails
        """
        normalized = self._normalize(data)
        jsonschema.validate(normalized, self.schema)
        return self._prepare_storage(normalized)

    def validate_partial(self, data: Dict) -> Dict:
        """
        Validate a partial update. Only supplied properties are checked.
        """
        normalized = self._normalize(data)
        partial_schema = copy.deepcopy(self.schema)
        partial_schema.pop('required', None)
        partial_schema['minProperties'] = 1
        jsonschema.validate(normalized, partial_schema)
        return self._prepare_storage(normalized)

    def get_all(self, page: int = 1, page_size: int = 20) -> Dict:
        """
        Get all objects with pagination.

        Args:
            page (int): Page number (1-based)
            page_size (int): Number of items per page

        Returns:
            dict: Paginated results with metadata
        """
        connection = None
        cursor = None
        try:
            connection = self._get_connection()
            cursor = connection.cursor(dictionary=True)
            offset = (page - 1) * page_size

            # Get total count
            count_query = f"SELECT COUNT(*) as total FROM {self.table_name}"
            cursor.execute(count_query)
            total_result = cursor.fetchone()
            total = total_result['total'] if total_result else 0

            # Get paginated data
            data_query = f"SELECT * FROM {self.table_name} ORDER BY id LIMIT %s OFFSET %s"
            cursor.execute(data_query, (page_size, offset))
            data = cursor.fetchall()
            serialized_data = [self._serialize_row(row) for row in data or []]

            return {
                'data': serialized_data,
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total': total,
                    'pages': (total + page_size - 1) // page_size
                }
            }
        except Error as e:
            logger.error(f"Error in get_all: {e}")
            raise
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    def get_by_id(self, object_id: int) -> Optional[Dict]:
        """
        Get object by ID.

        Args:
            object_id (int): Object ID

        Returns:
            dict or None: Object data if found
        """
        connection = None
        cursor = None
        try:
            connection = self._get_connection()
            cursor = connection.cursor(dictionary=True)
            query = f"SELECT * FROM {self.table_name} WHERE id = %s"
            cursor.execute(query, (object_id,))
            result = cursor.fetchone()
            return self._serialize_row(result) if result else None
        except Error as e:
            logger.error(f"Error in get_by_id: {e}")
            raise
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    def get_by_identifier(self, object_identifier: int) -> Optional[Dict]:
        """
        Get object by BACnet object identifier.

        Args:
            object_identifier (int): BACnet object identifier

        Returns:
            dict or None: Object data if found
        """
        connection = None
        cursor = None
        try:
            connection = self._get_connection()
            cursor = connection.cursor(dictionary=True)
            query = f"SELECT * FROM {self.table_name} WHERE object_identifier = %s"
            cursor.execute(query, (object_identifier,))
            result = cursor.fetchone()
            return self._serialize_row(result) if result else None
        except Error as e:
            logger.error(f"Error in get_by_identifier: {e}")
            raise
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    def create(self, data: Dict) -> int:
        """
        Create new object.

        Args:
            data (dict): Object data

        Returns:
            int: ID of created object
        """
        connection = None
        cursor = None
        try:
            validated_data = self.validate_data(data)
            if self.get_by_identifier(validated_data['object_identifier']):
                raise DuplicateIdentifier(validated_data['object_identifier'])

            connection = self._get_connection()
            cursor = connection.cursor()

            columns = list(validated_data.keys())
            placeholders = ', '.join(['%s'] * len(columns))
            values = list(validated_data.values())

            query = f"INSERT INTO {self.table_name} ({', '.join(columns)}) VALUES ({placeholders})"
            cursor.execute(query, values)
            connection.commit()
            return cursor.lastrowid
        except Error as e:
            logger.error(f"Error in create: {e}")
            if connection:
                connection.rollback()
            if getattr(e, 'errno', None) == 1062:
                raise DuplicateIdentifier(data.get('object_identifier')) from e
            raise
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    def update(self, object_id: int, data: Dict) -> bool:
        """
        Update existing object.

        Args:
            object_id (int): Object ID
            data (dict): Updated data

        Returns:
            bool: True if update successful
        """
        connection = None
        cursor = None
        try:
            if not self.get_by_id(object_id):
                return False

            validated_data = self.validate_partial(data)
            if 'object_identifier' in validated_data:
                existing = self.get_by_identifier(validated_data['object_identifier'])
                if existing and existing.get('id') != object_id:
                    raise DuplicateIdentifier(validated_data['object_identifier'])

            connection = self._get_connection()
            cursor = connection.cursor()

            set_clauses = [f"{key} = %s" for key in validated_data.keys()]
            values = list(validated_data.values()) + [object_id]

            query = f"UPDATE {self.table_name} SET {', '.join(set_clauses)} WHERE id = %s"
            cursor.execute(query, values)
            connection.commit()
            return cursor.rowcount > 0
        except Error as e:
            logger.error(f"Error in update: {e}")
            if connection:
                connection.rollback()
            raise
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    def delete(self, object_id: int) -> bool:
        """
        Delete object by ID.

        Args:
            object_id (int): Object ID

        Returns:
            bool: True if deletion successful
        """
        connection = None
        cursor = None
        try:
            connection = self._get_connection()
            cursor = connection.cursor()
            query = f"DELETE FROM {self.table_name} WHERE id = %s"
            cursor.execute(query, (object_id,))
            connection.commit()
            return cursor.rowcount > 0
        except Error as e:
            logger.error(f"Error in delete: {e}")
            if connection:
                connection.rollback()
            raise
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

class UserModel:
    """
    User management model for handling user operations.

    Provides functionality for user creation, authentication, and management.
    """

    def __init__(self):
        """Initialize user model."""
        self.table_name = 'tbl_users'

    def _get_connection(self):
        """
        Get database connection.

        Returns:
            mysql.connector.connection: Database connection object
        """
        try:
            connection = mysql.connector.connect(**DATABASE_CONFIG)
            return connection
        except Error as e:
            logger.error(f"Error connecting to MySQL database: {e}")
            raise

    def _generate_uuid(self):
        """Generate a UUID for new users."""
        import uuid
        return str(uuid.uuid4())

    def _generate_salt(self):
        """Generate a salt for password hashing."""
        import hashlib
        import secrets
        return hashlib.sha256(secrets.token_bytes(32)).hexdigest()

    def _hash_password(self, password: str, salt: str) -> str:
        """
        Hash password with salt.

        Args:
            password (str): Plain text password
            salt (str): Salt for hashing

        Returns:
            str: Hashed password
        """
        import hashlib
        return hashlib.sha512((password + salt).encode()).hexdigest()

    def validate_create_data(self, data: Dict) -> Dict:
        """
        Validate user creation data.

        Args:
            data (dict): User data to validate

        Returns:
            dict: Validated data

        Raises:
            jsonschema.ValidationError: If validation fails
        """
        try:
            jsonschema.validate(data, USER_CREATE_SCHEMA)
            return data
        except jsonschema.ValidationError as e:
            logger.error(f"User creation data validation error: {e}")
            raise

    def validate_update_data(self, data: Dict) -> Dict:
        """
        Validate user update data.

        Args:
            data (dict): User data to validate

        Returns:
            dict: Validated data

        Raises:
            jsonschema.ValidationError: If validation fails
        """
        try:
            jsonschema.validate(data, USER_UPDATE_SCHEMA)
            return data
        except jsonschema.ValidationError as e:
            logger.error(f"User update data validation error: {e}")
            raise

    def validate_login_data(self, data: Dict) -> Dict:
        """
        Validate user login data.

        Args:
            data (dict): Login data to validate

        Returns:
            dict: Validated data

        Raises:
            jsonschema.ValidationError: If validation fails
        """
        try:
            jsonschema.validate(data, USER_LOGIN_SCHEMA)
            return data
        except jsonschema.ValidationError as e:
            logger.error(f"User login data validation error: {e}")
            raise

    def validate_logout_data(self, data: Dict) -> Dict:
        """
        Validate user logout data.

        Args:
            data (dict): Logout data to validate

        Returns:
            dict: Validated data

        Raises:
            jsonschema.ValidationError: If validation fails
        """
        try:
            jsonschema.validate(data, USER_LOGOUT_SCHEMA)
            return data
        except jsonschema.ValidationError as e:
            logger.error(f"User logout data validation error: {e}")
            raise

    def get_all(self, page: int = 1, page_size: int = 20) -> Dict:
        """
        Get all users with pagination.

        Args:
            page (int): Page number (1-based)
            page_size (int): Number of items per page

        Returns:
            dict: Paginated results with metadata
        """
        connection = None
        cursor = None
        try:
            connection = self._get_connection()
            cursor = connection.cursor(dictionary=True)
            offset = (page - 1) * page_size

            # Get total count
            count_query = f"SELECT COUNT(*) as total FROM {self.table_name}"
            cursor.execute(count_query)
            total_result = cursor.fetchone()
            total = total_result['total'] if total_result else 0

            # Get paginated data (exclude password and salt)
            data_query = f"SELECT id, name, uuid, display_name, email, is_admin FROM {self.table_name} ORDER BY id LIMIT %s OFFSET %s"
            cursor.execute(data_query, (page_size, offset))
            data = cursor.fetchall()

            return {
                'data': data or [],
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total': total,
                    'pages': (total + page_size - 1) // page_size
                }
            }
        except Error as e:
            logger.error(f"Error in get_all: {e}")
            raise
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    def get_by_id(self, user_id: int) -> Optional[Dict]:
        """
        Get user by ID.

        Args:
            user_id (int): User ID

        Returns:
            dict or None: User data if found (without password and salt)
        """
        connection = None
        cursor = None
        try:
            connection = self._get_connection()
            cursor = connection.cursor(dictionary=True)
            query = f"SELECT id, name, uuid, display_name, email, is_admin FROM {self.table_name} WHERE id = %s"
            cursor.execute(query, (user_id,))
            return cursor.fetchone()
        except Error as e:
            logger.error(f"Error in get_by_id: {e}")
            raise
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    def get_by_name(self, name: str) -> Optional[Dict]:
        """
        Get user by name.

        Args:
            name (str): Username

        Returns:
            dict or None: User data if found (without password and salt)
        """
        connection = None
        cursor = None
        try:
            connection = self._get_connection()
            cursor = connection.cursor(dictionary=True)
            query = f"SELECT id, name, uuid, display_name, email, is_admin FROM {self.table_name} WHERE name = %s"
            cursor.execute(query, (name,))
            return cursor.fetchone()
        except Error as e:
            logger.error(f"Error in get_by_name: {e}")
            raise
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    def get_by_uuid(self, user_uuid: str) -> Optional[Dict]:
        """
        Get user by UUID.

        Args:
            user_uuid (str): User UUID

        Returns:
            dict or None: User data if found (without password and salt)
        """
        connection = None
        cursor = None
        try:
            connection = self._get_connection()
            cursor = connection.cursor(dictionary=True)
            query = f"SELECT id, name, uuid, display_name, email, is_admin FROM {self.table_name} WHERE uuid = %s"
            cursor.execute(query, (user_uuid,))
            return cursor.fetchone()
        except Error as e:
            logger.error(f"Error in get_by_uuid: {e}")
            raise
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    def get_user_by_token(self, token: str) -> Optional[Dict]:
        """
        Resolve a non-expired session token to its user.

        Args:
            token (str): Bearer token issued by create_session

        Returns:
            dict or None: User data if the session is still valid
        """
        if not token:
            return None
        connection = None
        cursor = None
        try:
            connection = self._get_connection()
            cursor = connection.cursor(dictionary=True)
            query = (
                "SELECT u.id, u.name, u.uuid, u.display_name, u.email, u.is_admin "
                "FROM tbl_sessions s "
                "JOIN tbl_users u ON u.uuid = s.user_uuid "
                "WHERE s.token = %s AND s.utc_expires > UTC_TIMESTAMP()"
            )
            cursor.execute(query, (token,))
            return cursor.fetchone()
        except Error as e:
            logger.error(f"Error in get_user_by_token: {e}")
            raise
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    def create(self, data: Dict) -> int:
        """
        Create new user.

        Args:
            data (dict): User data

        Returns:
            int: ID of created user
        """
        connection = None
        cursor = None
        try:
            validated_data = self.validate_create_data(data)
            connection = self._get_connection()
            cursor = connection.cursor()

            # Generate UUID and salt
            uuid = self._generate_uuid()
            salt = self._generate_salt()
            hashed_password = self._hash_password(validated_data['password'], salt)

            # Prepare data for insertion
            insert_data = {
                'name': validated_data['name'],
                'uuid': uuid,
                'display_name': validated_data['display_name'],
                'email': validated_data['email'],
                'salt': salt,
                'password': hashed_password,
                'is_admin': validated_data.get('is_admin', False)
            }

            # Build INSERT query
            columns = list(insert_data.keys())
            placeholders = ', '.join(['%s'] * len(columns))
            values = list(insert_data.values())

            query = f"INSERT INTO {self.table_name} ({', '.join(columns)}) VALUES ({placeholders})"
            cursor.execute(query, values)
            connection.commit()
            return cursor.lastrowid
        except Error as e:
            logger.error(f"Error in create: {e}")
            if connection:
                connection.rollback()
            raise
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    def update(self, user_id: int, data: Dict) -> bool:
        """
        Update existing user.

        Args:
            user_id (int): User ID
            data (dict): Updated data

        Returns:
            bool: True if update successful
        """
        connection = None
        cursor = None
        try:
            validated_data = self.validate_update_data(data)
            connection = self._get_connection()
            cursor = connection.cursor()

            # Prepare update data
            update_data = {}
            for key, value in validated_data.items():
                if key == 'password':
                    # Hash new password
                    salt = self._generate_salt()
                    hashed_password = self._hash_password(value, salt)
                    update_data['password'] = hashed_password
                    update_data['salt'] = salt
                else:
                    update_data[key] = value

            if not update_data:
                return False

            # Build UPDATE query
            set_clauses = [f"{key} = %s" for key in update_data.keys()]
            values = list(update_data.values()) + [user_id]

            query = f"UPDATE {self.table_name} SET {', '.join(set_clauses)} WHERE id = %s"
            cursor.execute(query, values)
            connection.commit()
            return cursor.rowcount > 0
        except Error as e:
            logger.error(f"Error in update: {e}")
            if connection:
                connection.rollback()
            raise
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    def delete(self, user_id: int) -> bool:
        """
        Delete user by ID.

        Args:
            user_id (int): User ID

        Returns:
            bool: True if deletion successful
        """
        connection = None
        cursor = None
        try:
            connection = self._get_connection()
            cursor = connection.cursor()
            query = f"DELETE FROM {self.table_name} WHERE id = %s"
            cursor.execute(query, (user_id,))
            connection.commit()
            return cursor.rowcount > 0
        except Error as e:
            logger.error(f"Error in delete: {e}")
            if connection:
                connection.rollback()
            raise
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    def authenticate(self, name: str, password: str) -> Optional[Dict]:
        """
        Authenticate user with name and password.

        Args:
            name (str): Username
            password (str): Plain text password

        Returns:
            dict or None: User data if authentication successful (without password and salt)
        """
        connection = None
        cursor = None
        try:
            connection = self._get_connection()
            cursor = connection.cursor(dictionary=True)

            # Get user with password and salt
            query = f"SELECT id, name, uuid, display_name, email, salt, password, is_admin FROM {self.table_name} WHERE name = %s"
            cursor.execute(query, (name,))
            user = cursor.fetchone()

            if not user:
                return None

            # Verify password
            hashed_password = self._hash_password(password, user['salt'])
            if hashed_password != user['password']:
                return None

            # Return user data without password and salt
            return {
                'id': user['id'],
                'name': user['name'],
                'uuid': user['uuid'],
                'display_name': user['display_name'],
                'email': user['email'],
                'is_admin': user['is_admin']
            }
        except Error as e:
            logger.error(f"Error in authenticate: {e}")
            raise
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    def create_session(self, user_uuid: str, hours: int = 12) -> str:
        """
        Persist a login session and return its bearer token.

        Args:
            user_uuid (str): User UUID stored on tbl_users
            hours (int): Session lifetime in hours

        Returns:
            str: Opaque session token
        """
        import secrets
        connection = None
        cursor = None
        try:
            token = secrets.token_urlsafe(32)
            expires = datetime.utcnow() + timedelta(hours=hours)
            connection = self._get_connection()
            cursor = connection.cursor()
            query = ("INSERT INTO tbl_sessions (user_uuid, token, utc_expires) "
                     "VALUES (%s, %s, %s)")
            cursor.execute(query, (user_uuid, token, expires.strftime('%Y-%m-%d %H:%M:%S')))
            connection.commit()
            return token
        except Error as e:
            logger.error(f"Error in create_session: {e}")
            if connection:
                connection.rollback()
            raise
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    def revoke_sessions(self, user_uuid: str) -> None:
        """Delete every session belonging to a user."""
        connection = None
        cursor = None
        try:
            connection = self._get_connection()
            cursor = connection.cursor()
            cursor.execute("DELETE FROM tbl_sessions WHERE user_uuid = %s", (user_uuid,))
            connection.commit()
        except Error as e:
            logger.error(f"Error in revoke_sessions: {e}")
            if connection:
                connection.rollback()
            raise
        finally:
            if cursor:
                cursor.close()
            if connection and connection.is_connected():
                connection.close()

    def logout(self, user_id: int = None, name: str = None, token: str = None, uuid: str = None) -> bool:
        """
        Logout a user and revoke that user's sessions.

        A login token or user UUID is accepted in addition to user id and name.
        When several identifiers are present, the token is used first.

        Args:
            user_id (int, optional): User ID
            name (str, optional): Username
            token (str, optional): Session token returned by login
            uuid (str, optional): User UUID

        Returns:
            bool: True if logout successful
        """
        try:
            user = None
            if token:
                user = self.get_user_by_token(token)
            elif uuid:
                user = self.get_by_uuid(uuid)
            elif user_id:
                user = self.get_by_id(user_id)
            elif name:
                user = self.get_by_name(name)

            if not user:
                return False

            ActivityLog().write(user['id'], 'LOGOUT', 'user', user['name'])
            self.revoke_sessions(user['uuid'])
            logger.info(f"User {user['name']} (ID: {user['id']}) logged out")
            return True
        except Exception as e:
            logger.error(f"Error in logout: {e}")
            return False

# Model instances for each BACnet object type
AnalogInputModel = BaseModel('tbl_analog_input_objects', ANALOG_INPUT_SCHEMA)
AnalogOutputModel = BaseModel('tbl_analog_output_objects', ANALOG_OUTPUT_SCHEMA)
AnalogValueModel = BaseModel('tbl_analog_value_objects', ANALOG_INPUT_SCHEMA)  # Same schema as input
BinaryInputModel = BaseModel('tbl_binary_input_objects', BINARY_INPUT_SCHEMA)
BinaryOutputModel = BaseModel('tbl_binary_output_objects', BINARY_OUTPUT_SCHEMA)
BinaryValueModel = BaseModel('tbl_binary_value_objects', BINARY_VALUE_SCHEMA)
MultiStateInputModel = BaseModel('tbl_multi_state_input_objects', MULTI_STATE_INPUT_SCHEMA)
MultiStateOutputModel = BaseModel('tbl_multi_state_output_objects', MULTI_STATE_OUTPUT_SCHEMA)
MultiStateValueModel = BaseModel('tbl_multi_state_value_objects', MULTI_STATE_INPUT_SCHEMA)  # Same schema as input

# User model instance
UserModel = UserModel()

# Model registry for easy access
MODELS = {
    'analog_input': AnalogInputModel,
    'analog_output': AnalogOutputModel,
    'analog_value': AnalogValueModel,
    'binary_input': BinaryInputModel,
    'binary_output': BinaryOutputModel,
    'binary_value': BinaryValueModel,
    'multi_state_input': MultiStateInputModel,
    'multi_state_output': MultiStateOutputModel,
    'multi_state_value': MultiStateValueModel,
    'user': UserModel
}
