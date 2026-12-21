-- Ownership is a reporting layer. Legal payees stay as they are in AP; grouping never changes who gets paid.
CREATE TABLE IF NOT EXISTS payee (payee_id TEXT PRIMARY KEY, payee_name TEXT, category TEXT, annual_spend_usd INTEGER);
CREATE TABLE IF NOT EXISTS payment (invoice_id TEXT PRIMARY KEY, payee_id TEXT REFERENCES payee, paid_on TEXT, amount_usd REAL);
CREATE TABLE IF NOT EXISTS ownership (
  strategy TEXT, payee_id TEXT REFERENCES payee, parent TEXT, verdict TEXT,
  needs_review INTEGER, evidence_url TEXT, PRIMARY KEY (strategy, payee_id));

CREATE VIEW IF NOT EXISTS group_exposure AS
SELECT o.strategy, o.parent, COUNT(*) AS payees, SUM(p.annual_spend_usd) AS spend_usd,
       ROUND(100.0 * SUM(p.annual_spend_usd) / (SELECT SUM(annual_spend_usd) FROM payee), 1) AS share_pct
FROM ownership o JOIN payee p USING (payee_id)
GROUP BY o.strategy, o.parent;
