-- Hanbit Precision (fictional) — a deliberately "realistic-messy" manufacturing DB
-- for practicing ontology building with NVIDIA Auto Ontology.
--
-- Messiness on purpose (this is what customer data usually looks like):
--   * cryptic legacy column names (cust_cd, so_dt, ng_qty, disc_rt, active_yn ...)
--   * several foreign keys are NOT declared (Auto Ontology must infer them)
--   * "revenue" can mean 3 different things (order amount / invoiced amount / net of returns)
--   * coded values (status 'C','X', item_type 'FG','RM', shift 'D','N') without lookup tables
--   * a legacy copy table (erp.so_h_2023) with the same shape as erp.so_h

DROP SCHEMA IF EXISTS mst CASCADE;
DROP SCHEMA IF EXISTS erp CASCADE;
DROP SCHEMA IF EXISTS mes CASCADE;
DROP SCHEMA IF EXISTS qms CASCADE;
CREATE SCHEMA mst;
CREATE SCHEMA erp;
CREATE SCHEMA mes;
CREATE SCHEMA qms;

-- ---------- master data ----------
CREATE TABLE mst.rgn (
  rgn_cd   varchar(4) PRIMARY KEY,
  rgn_nm   varchar(40) NOT NULL,
  cntry_cd char(2) NOT NULL
);

CREATE TABLE mst.cust_m (
  cust_cd   varchar(8) PRIMARY KEY,
  cust_nm   varchar(80) NOT NULL,
  rgn_cd    varchar(4) REFERENCES mst.rgn(rgn_cd),   -- declared FK
  cust_grp  varchar(3),          -- 'OEM','DST'(distributor),'GOV'
  reg_dt    date,
  active_yn char(1) DEFAULT 'Y'
);

CREATE TABLE mst.item_m (
  item_cd   varchar(10) PRIMARY KEY,
  item_nm   varchar(80) NOT NULL,
  item_type varchar(3) NOT NULL, -- 'FG' finished good, 'SFG' semi-finished, 'RM' raw material
  uom       varchar(4) NOT NULL, -- 'EA','KG','M'
  std_cost  numeric(12,2)
);

-- ---------- ERP: sales ----------
CREATE TABLE erp.so_h (            -- sales order header
  so_no   varchar(12) PRIMARY KEY,
  cust_cd varchar(8) NOT NULL,     -- FK to mst.cust_m NOT declared
  so_dt   date NOT NULL,
  status  char(1) NOT NULL,        -- 'O' open, 'S' shipped, 'C' closed, 'X' cancelled
  cur     char(3) NOT NULL DEFAULT 'KRW'
);

CREATE TABLE erp.so_h_2023 (LIKE erp.so_h INCLUDING ALL);  -- legacy archive copy

CREATE TABLE erp.so_d (            -- sales order lines
  so_no     varchar(12) NOT NULL REFERENCES erp.so_h(so_no),
  line_no   smallint NOT NULL,
  item_cd   varchar(10) NOT NULL,  -- FK to mst.item_m NOT declared
  qty       integer NOT NULL,
  unit_prc  numeric(12,2) NOT NULL,
  disc_rt   numeric(5,4) NOT NULL DEFAULT 0,
  PRIMARY KEY (so_no, line_no)
);

CREATE TABLE erp.inv_h (           -- invoice (tax invoice) header
  inv_no  varchar(12) PRIMARY KEY,
  so_no   varchar(12) NOT NULL,    -- FK NOT declared
  cust_cd varchar(8) NOT NULL,     -- FK NOT declared
  inv_dt  date NOT NULL
);

CREATE TABLE erp.inv_d (           -- invoice lines; amt excludes VAT
  inv_no  varchar(12) NOT NULL REFERENCES erp.inv_h(inv_no),
  line_no smallint NOT NULL,
  item_cd varchar(10) NOT NULL,
  qty     integer NOT NULL,
  amt     numeric(14,2) NOT NULL,  -- supply amount (VAT excluded)
  vat_amt numeric(14,2) NOT NULL,  -- 10% VAT
  PRIMARY KEY (inv_no, line_no)
);

CREATE TABLE erp.rtn (             -- customer returns (credit notes)
  rtn_no    varchar(12) PRIMARY KEY,
  inv_no    varchar(12) NOT NULL,  -- FK NOT declared
  item_cd   varchar(10) NOT NULL,
  rtn_qty   integer NOT NULL,
  rtn_amt   numeric(14,2) NOT NULL, -- VAT excluded
  rtn_dt    date NOT NULL,
  reason_cd varchar(3)              -- 'DEF' defect, 'WRG' wrong item, 'LAT' late delivery
);

-- ---------- MES: production ----------
CREATE TABLE mes.eqp (
  eqp_id   varchar(8) PRIMARY KEY,
  eqp_nm   varchar(60) NOT NULL,
  line_cd  varchar(4) NOT NULL,    -- 'L1','L2','L3'
  plant_cd varchar(4) NOT NULL     -- 'P100' Pyeongtaek, 'P200' Gumi
);

CREATE TABLE mes.wo (              -- work order
  wo_no    varchar(12) PRIMARY KEY,
  item_cd  varchar(10) NOT NULL,   -- FK NOT declared
  eqp_id   varchar(8) NOT NULL REFERENCES mes.eqp(eqp_id),
  plan_qty integer NOT NULL,
  start_dt timestamp NOT NULL,
  end_dt   timestamp,
  status   char(1) NOT NULL        -- 'P' planned, 'R' running, 'D' done
);

CREATE TABLE mes.prod_rslt (       -- production result per work order per shift
  wo_no    varchar(12) NOT NULL,   -- FK NOT declared
  seq      smallint NOT NULL,
  rslt_dt  date NOT NULL,
  shift_cd char(1) NOT NULL,       -- 'D' day, 'N' night
  good_qty integer NOT NULL,
  ng_qty   integer NOT NULL,       -- "no good" = defective quantity
  PRIMARY KEY (wo_no, seq)
);

CREATE TABLE mes.dt_log (          -- equipment downtime log
  dt_id     serial PRIMARY KEY,
  eqp_id    varchar(8) NOT NULL,   -- FK NOT declared
  dt_start  timestamp NOT NULL,
  dt_end    timestamp NOT NULL,
  dt_reason varchar(4) NOT NULL    -- 'PM' planned maint, 'BRK' breakdown, 'CHG' changeover, 'MAT' material shortage
);

-- ---------- QMS: quality ----------
CREATE TABLE qms.defect_code (
  defect_cd varchar(4) PRIMARY KEY,
  defect_nm varchar(60) NOT NULL,
  category  varchar(20) NOT NULL
);

CREATE TABLE qms.defect (          -- inspection defect records
  defect_id  serial PRIMARY KEY,
  wo_no      varchar(12) NOT NULL, -- FK NOT declared
  defect_cd  varchar(4) NOT NULL REFERENCES qms.defect_code(defect_cd),
  defect_qty integer NOT NULL,
  insp_dt    date NOT NULL
);
