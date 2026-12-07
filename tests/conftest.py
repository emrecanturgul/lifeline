import os

# dummy settings so tests (and ci) never need a real .env; must run before `app` is imported
os.environ.update(
    {
        "SUPABASE_URL": "https://testref.supabase.co",
        "SUPABASE_PUBLISHABLE_KEY": "test",
        "SUPABASE_SECRET_KEY": "test",
        "SUPABASE_DB_PASSWORD": "test",
        "SUPABASE_DB_HOST": "localhost",
        "ENVIRONMENT": "test",
    }
)
