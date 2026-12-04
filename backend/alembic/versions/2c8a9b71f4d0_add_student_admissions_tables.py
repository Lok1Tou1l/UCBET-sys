"""add student admissions tables

Revision ID: 2c8a9b71f4d0
Revises: 7dd416153984
Create Date: 2026-12-03 08:53:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "2c8a9b71f4d0"
down_revision: Union[str, Sequence[str], None] = "7dd416153984"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "admission_programs",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("name_ar", sa.String(length=120), nullable=False),
        sa.Column("level", sa.String(length=8), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "student_applications",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("academic_year", sa.String(length=9), nullable=False),
        sa.Column("program_id", sa.String(length=64), nullable=True),
        sa.Column("reference", sa.String(length=40), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("first_name", sa.String(length=80), nullable=False),
        sa.Column("last_name", sa.String(length=80), nullable=False),
        sa.Column("sex", sa.String(length=1), nullable=False),
        sa.Column("birth_date", sa.Date(), nullable=True),
        sa.Column("birth_place", sa.String(length=120), nullable=False),
        sa.Column("nationality", sa.String(length=80), nullable=False),
        sa.Column("phone", sa.String(length=32), nullable=False),
        sa.Column("address", sa.String(length=240), nullable=False),
        sa.Column("baccalaureate_year", sa.Integer(), nullable=True),
        sa.Column("baccalaureate_stream", sa.String(length=100), nullable=False),
        sa.Column("baccalaureate_average", sa.Numeric(precision=4, scale=2), nullable=True),
        sa.Column("previous_institution", sa.String(length=160), nullable=True),
        sa.Column("previous_degree", sa.String(length=100), nullable=True),
        sa.Column("decision_comment", sa.Text(), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["program_id"], ["admission_programs.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("reference"),
        sa.UniqueConstraint("user_id", "academic_year", name="uq_student_application_year"),
    )
    with op.batch_alter_table("student_applications", schema=None) as batch_op:
        batch_op.create_index("ix_student_applications_user_id", ["user_id"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("student_applications", schema=None) as batch_op:
        batch_op.drop_index("ix_student_applications_user_id")
    op.drop_table("student_applications")
    op.drop_table("admission_programs")
