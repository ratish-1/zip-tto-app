"""Aggregate exports for the fixed v1.1 pilot, with reconciliation to the order ledger."""

from pathlib import Path
import numpy as np


def export_advanced(db):
    db.execute(Path("advanced.sql").read_text())
    groups = db.sql("select * from segments").df()
    trends = db.sql("select * from weekly_trends").df()
    retention = db.sql("select * from weekly_retention").df()
    n, count, net, cm = db.sql("""
        select count(*),count(distinct customer_id),sum(gmv-refund),sum(cm)
        from post where band='Night'
    """).fetchone()
    assert groups.buyers.sum() == count == 8968
    assert groups.orders.sum() == trends.orders.sum() == n == 29343
    assert retention.loc[retention.wk == retention.first_week, "active"].sum() == count
    assert retention.loc[retention.wk == 8, "returned"].isna().all()
    assert (retention.returned.fillna(0) <= retention.active).all()
    np.testing.assert_allclose(
        [
            groups.net_gmv.sum(),
            groups.contribution.sum(),
            trends.query("wk==8").running_cm.sum(),
        ],
        [net, cm, cm],
        atol=0.001,
        rtol=0,
    )
    for name, frame in [
        ("segments", groups),
        ("weekly_trends", trends),
        ("weekly_retention", retention),
    ]:
        assert "customer_id" not in frame
        frame.to_csv(f"results/{name}.csv", index=False)


if __name__ == "__main__":
    from check import db

    export_advanced(db)
