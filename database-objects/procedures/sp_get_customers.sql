CREATE OR ALTER PROCEDURE dbo.sp_get_customers
AS
BEGIN
    SET NOCOUNT ON;

    SELECT id, code, full_name
    FROM dbo.customers
    ORDER BY id;
END;
