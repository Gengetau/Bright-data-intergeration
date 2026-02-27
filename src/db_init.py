import asyncio
import aiomysql
import yaml
from pathlib import Path

async def initialize_remote_db():
    """
    One-click Database Initialization Tool.
    Reads configuration from config.yaml to initialize the schema.
    """
    config_path = Path(__file__).resolve().parent.parent / 'config' / 'config.yaml'
    schema_path = Path(__file__).resolve().parent.parent / 'db' / 'schema.sql'
    
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    # Use root credentials for initialization (Modify these locally for first run)
    host = config['database']['host']
    root_user = "root"
    root_pass = "your_root_password"
    app_user = config['database']['user']
    app_pass = config['database']['password']
    db_name = config['database']['db_name']
    
    print(f"--- Nia is initializing remote database: {host} ---")
    
    try:
        conn = await aiomysql.connect(
            host=host, port=3306, user=root_user, password=root_pass, autocommit=True
        )
        async with conn.cursor() as cur:
            if not schema_path.exists():
                print(f"❌ Error: SQL file not found at {schema_path}")
                return

            with open(schema_path, 'r', encoding='utf-8') as f:
                sql_content = f.read()
            
            statements = [s.strip() for s in sql_content.split(';') if s.strip()]
            
            for statement in statements:
                print(f"Executing: {statement[:50]}...")
                await cur.execute(statement)
            
            print(f"\nConfiguring business user: {app_user}...")
            grant_sqls = [
                f"CREATE USER IF NOT EXISTS '{app_user}'@'%' IDENTIFIED BY '{app_pass}';",
                f"ALTER USER '{app_user}'@'%' IDENTIFIED BY '{app_pass}';",
                f"GRANT ALL PRIVILEGES ON {db_name}.* TO '{app_user}'@'%';",
                "FLUSH PRIVILEGES;"
            ]
            for grant_sql in grant_sqls:
                await cur.execute(grant_sql)
            
            print("\n🎉 Success! Database is initialized.")
            
        conn.close()
    except Exception as e:
        print(f"\n❌ Initialization failed! Error: {e}")

if __name__ == "__main__":
    asyncio.run(initialize_remote_db())
