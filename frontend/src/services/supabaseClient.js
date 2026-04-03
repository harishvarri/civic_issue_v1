import { createClient } from '@supabase/supabase-js';

const SUPABASE_URL = 'https://mklxlvalyrzsntugfwdm.supabase.co';
const SUPABASE_KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im1rbHhsdmFseXJ6c250dWdmd2RtIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzQxOTQ2NzEsImV4cCI6MjA4OTc3MDY3MX0.bhzI36vnKe4161olzUuYfkMGJfZ-3dia_bBA1QsBwlY';

export const supabase = createClient(SUPABASE_URL, SUPABASE_KEY);
