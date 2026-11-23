"""Initial schema for AI Slop Analyzer

Revision ID: 001_initial_schema
Revises: 
Create Date: 2026-11-23

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '001_initial_schema'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # scans table
    op.create_table(
        'scans',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('target_type', sa.String(length=20), nullable=False),
        sa.Column('target', sa.String(length=2048), nullable=False),
        sa.Column('status', sa.String(length=30), nullable=False, server_default='queued'),
        sa.Column('score', sa.Float(), nullable=True),
        sa.Column('band', sa.String(length=30), nullable=True),
        sa.Column('confidence', sa.String(length=20), nullable=True),
        sa.Column('has_consent', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('pages_analyzed', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('total_pages', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
    )

    # scan_pages table
    op.create_table(
        'scan_pages',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('scan_id', sa.String(length=36), sa.ForeignKey('scans.id', ondelete='CASCADE'), nullable=False),
        sa.Column('url', sa.String(length=2048), nullable=False),
        sa.Column('status_code', sa.Integer(), nullable=True),
        sa.Column('bytes', sa.Integer(), nullable=True),
        sa.Column('analyzed', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )

    # findings table
    op.create_table(
        'findings',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('scan_id', sa.String(length=36), sa.ForeignKey('scans.id', ondelete='CASCADE'), nullable=False),
        sa.Column('rule_id', sa.String(length=100), nullable=False),
        sa.Column('category', sa.String(length=50), nullable=False),
        sa.Column('severity', sa.String(length=20), nullable=False),
        sa.Column('location', sa.String(length=1024), nullable=False),
        sa.Column('evidence', sa.Text(), nullable=False),
        sa.Column('fix_template_id', sa.String(length=100), nullable=True),
        sa.Column('why_it_matters', sa.Text(), nullable=True),
        sa.Column('suggested_fix', sa.Text(), nullable=True),
        sa.Column('disputed', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('dispute_reason', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )

    # rules table
    op.create_table(
        'rules',
        sa.Column('id', sa.String(length=100), primary_key=True),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('category', sa.String(length=50), nullable=False),
        sa.Column('severity', sa.String(length=20), nullable=False),
        sa.Column('points', sa.Integer(), nullable=False),
        sa.Column('detector', sa.String(length=50), nullable=False),
        sa.Column('version', sa.String(length=20), nullable=False, server_default='1.0.0'),
        sa.Column('enabled', sa.Boolean(), nullable=False, server_default='1'),
        sa.Column('description', sa.Text(), nullable=True),
    )

    # fix_templates table
    op.create_table(
        'fix_templates',
        sa.Column('id', sa.String(length=100), primary_key=True),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('what', sa.Text(), nullable=False),
        sa.Column('why', sa.Text(), nullable=False),
        sa.Column('example', sa.Text(), nullable=False),
        sa.Column('effort', sa.String(length=10), nullable=False),
    )


def downgrade() -> None:
    op.drop_table('fix_templates')
    op.drop_table('rules')
    op.drop_table('findings')
    op.drop_table('scan_pages')
    op.drop_table('scans')
