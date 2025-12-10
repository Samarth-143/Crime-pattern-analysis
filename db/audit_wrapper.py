"""
A wrapper class for database operations that automatically logs all actions to the audit_log table.
"""

import functools
from typing import Any, Optional, Dict, List
import utils
from datetime import datetime

class AuditWrapper:
    def __init__(self, user: str):
        self.user = user

    def _log_operation(self, action_type: str, table_name: str, record_id: Optional[int] = None, details: Optional[str] = None):
        """Log an operation to the audit_log table"""
        try:
            utils.execute(
                """
                INSERT INTO audit_log 
                (action_type, table_name, record_id, details) 
                VALUES (%s, %s, %s, %s)
                """,
                [action_type, table_name, record_id, details]
            )
        except Exception as e:
            print(f"Warning: Failed to log audit entry: {str(e)}")

    def insert(self, table_name: str, data: Dict[str, Any]) -> int:
        """Insert a record with audit logging"""
        record_id = utils.insert_record(table_name, data)
        self._log_operation(
            'INSERT',
            table_name,
            record_id,
            f"User {self.user} inserted record with data: {str(data)}"
        )
        return record_id

    def update(self, table_name: str, record_id: int, data: Dict[str, Any]) -> None:
        """Update a record with audit logging"""
        utils.update_record(table_name, record_id, data)
        self._log_operation(
            'UPDATE',
            table_name,
            record_id,
            f"User {self.user} updated record with data: {str(data)}"
        )

    def delete(self, table_name: str, record_id: int) -> None:
        """Delete a record with audit logging"""
        utils.delete_record(table_name, record_id)
        self._log_operation(
            'DELETE',
            table_name,
            record_id,
            f"User {self.user} deleted record"
        )

    def execute_transaction(self, statements: List[str]) -> None:
        """Execute multiple statements in a transaction with audit logging"""
        try:
            with utils.Transaction() as transaction:
                self._log_operation('BEGIN', 'transaction', None, f"User {self.user} started transaction")
                
                for stmt in statements:
                    transaction.execute(stmt)
                
                self._log_operation('COMMIT', 'transaction', None, f"User {self.user} committed transaction")
        except Exception as e:
            self._log_operation('ROLLBACK', 'transaction', None, f"User {self.user} transaction rolled back: {str(e)}")
            raise

    def batch_insert(self, table_name: str, records: List[Dict[str, Any]]) -> List[int]:
        """Insert multiple records with audit logging"""
        record_ids = []
        try:
            with utils.Transaction() as transaction:
                self._log_operation(
                    'BEGIN_BATCH',
                    table_name,
                    None,
                    f"User {self.user} started batch insert of {len(records)} records"
                )
                
                for record in records:
                    record_id = utils.insert_record(table_name, record)
                    record_ids.append(record_id)
                    self._log_operation(
                        'BATCH_INSERT',
                        table_name,
                        record_id,
                        f"User {self.user} inserted record in batch: {str(record)}"
                    )
                
                self._log_operation(
                    'END_BATCH',
                    table_name,
                    None,
                    f"User {self.user} completed batch insert of {len(records)} records"
                )
        except Exception as e:
            self._log_operation(
                'BATCH_ERROR',
                table_name,
                None,
                f"User {self.user} batch insert failed: {str(e)}"
            )
            raise
        
        return record_ids