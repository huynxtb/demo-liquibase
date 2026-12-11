CREATE OR ALTER PROCEDURE dbo.sp_get_customers
AS
BEGIN
    SET NOCOUNT ON;

    SELECT customer_id, name, email, created_at
    FROM dbo.customers
    ORDER BY customer_id;
END;
