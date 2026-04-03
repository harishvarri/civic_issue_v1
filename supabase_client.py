import os
from supabase import create_client, Client

SUPABASE_URL = "https://mklxlvalyrzsntugfwdm.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im1rbHhsdmFseXJ6c250dWdmd2RtIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzQxOTQ2NzEsImV4cCI6MjA4OTc3MDY3MX0.bhzI36vnKe4161olzUuYfkMGJfZ-3dia_bBA1QsBwlY"

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def get_supabase_client() -> Client:
    return supabase
