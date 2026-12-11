IF OBJECT_ID(N'dbo.customers', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.customers (
        id          UNIQUEIDENTIFIER NOT NULL
                    CONSTRAINT df_customers_id DEFAULT NEWSEQUENTIALID(),
        code        NVARCHAR(50)     NOT NULL,
        full_name   NVARCHAR(200)    NOT NULL,
        email       NVARCHAR(255)    NOT NULL,
        CONSTRAINT pk_customers PRIMARY KEY (id)
    );
END;
