DECLARE @cutoff_date DATE;
SELECT TOP 100
    customer_id,
    ISNULL(email, 'missing') AS email,
    CONVERT(VARCHAR(10), GETDATE(), 120) AS load_dt
INTO #stg_customers
FROM dbo.customers;

CREATE TABLE dbo.dim_customer (
    customer_sk INT IDENTITY(1,1) PRIMARY KEY,
    customer_id INT NOT NULL
);

DECLARE cust_cursor CURSOR FOR SELECT customer_id FROM #stg_customers;
