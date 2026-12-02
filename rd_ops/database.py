import sys

from rd_crm import db as crm_db
from rd_import import db as import_db
from rd_stock import database as stock_db


def migrate_all(engine, config=None) -> None:
    """Apply additive schemas in dependency order under crash-safe locks."""
    with import_db.sync_lock(engine):
        import_db.initialize(engine, config)
    stock_db.migrate(engine)
    crm_db.migrate(engine)
    from rd_crm import currency, supplier_catalog
    currency.ensure_source_defaults(engine)
    try:
        # Approved suppliers get their CRM profiles on every deploy; repeat runs change nothing.
        result = supplier_catalog.sync_profiles(engine)
        for problem in result.get('skipped', ()):
            print(f'Supplier catalog: skipped {problem}', file=sys.stderr)
    except Exception as error:
        # A catalog problem is reported by preflight; it never blocks a schema migration.
        print(f'Supplier catalog not applied: {error}', file=sys.stderr)


def ready(engine) -> bool:
    return crm_db.ready(engine) and stock_db.ready(engine)
