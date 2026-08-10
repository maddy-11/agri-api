"""Add farmer profile columns and supporting indexes.

The `agri-api` database was imported from an existing dump, so this migration
is written to run safely on top of it: every column/index is added only when
missing.

Revision ID: 0001
Revises:
Create Date: 2026-08-10
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

PROFILE_COLUMNS = [
    ("cnic", sa.String(15)),
    ("gender", sa.String(20)),
    ("date_of_birth", sa.Date()),
    ("province", sa.String(100)),
    ("district", sa.String(100)),
    ("tehsil", sa.String(100)),
    ("village", sa.String(100)),
    ("permanent_address", sa.Text()),
]

INDEXES = [
    ("ix_users_phone_number", "users", ["phone_number"], False),
    ("ix_farmer_parcels_user_id", "farmer_parcels", ["user_id"], False),
    ("ix_farmer_analysis_parcel_id", "farmer_analysis", ["parcel_id"], False),
    ("ix_parcel_costs_parcel_id", "parcel_costs", ["parcel_id"], False),
    ("ix_field_observations_parcel_id", "field_observations", ["parcel_id"], False),
    ("ix_soil_health_records_parcel_id", "soil_health_records", ["parcel_id"], False),
    ("ix_alert_history_user_id", "alert_history", ["user_id"], False),
    ("ix_sms_verification_phone_number", "sms_verification", ["phone_number"], False),
]


def _existing_columns(table: str) -> set[str]:
    inspector = sa.inspect(op.get_bind())
    if table not in inspector.get_table_names():
        return set()
    return {c["name"] for c in inspector.get_columns(table)}


def _existing_indexes(table: str) -> set[str]:
    inspector = sa.inspect(op.get_bind())
    if table not in inspector.get_table_names():
        return set()
    return {i["name"] for i in inspector.get_indexes(table)}


def upgrade() -> None:
    present = _existing_columns("users")
    for name, coltype in PROFILE_COLUMNS:
        if name not in present:
            op.add_column("users", sa.Column(name, coltype, nullable=True))

    # `email` must stay unique — mobile logins derive the email from the number.
    if "users" in sa.inspect(op.get_bind()).get_table_names():
        constraints = {
            c["name"]
            for c in sa.inspect(op.get_bind()).get_unique_constraints("users")
        }
        if "uq_users_email" not in constraints:
            op.execute(
                "ALTER TABLE users ADD CONSTRAINT uq_users_email UNIQUE (email)"
            )

    for index_name, table, columns, unique in INDEXES:
        if index_name not in _existing_indexes(table):
            op.create_index(index_name, table, columns, unique=unique)


def downgrade() -> None:
    for index_name, table, _cols, _u in INDEXES:
        if index_name in _existing_indexes(table):
            op.drop_index(index_name, table_name=table)

    op.execute("ALTER TABLE users DROP CONSTRAINT IF EXISTS uq_users_email")

    present = _existing_columns("users")
    for name, _coltype in PROFILE_COLUMNS:
        if name in present:
            op.drop_column("users", name)
