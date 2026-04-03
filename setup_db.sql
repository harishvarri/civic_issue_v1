-- Run this in your Supabase SQL Editor to create the complaints table

CREATE TABLE IF NOT EXISTS complaints (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    image_url TEXT NOT NULL,
    category TEXT NOT NULL,
    confidence FLOAT NOT NULL,
    priority TEXT NOT NULL,
    department TEXT NOT NULL,
    latitude FLOAT NOT NULL,
    longitude FLOAT NOT NULL,
    status TEXT NOT NULL DEFAULT 'submitted',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Note: You should also create a storage bucket named "complaints" and make it public.

-- Enable Row Level Security (RLS) on the table
ALTER TABLE complaints ENABLE ROW LEVEL SECURITY;

-- Allow anonymous users to view complaints (for dashboard)
CREATE POLICY "Allow public read access" ON complaints
    FOR SELECT TO anon
    USING (true);

-- Allow anonymous users to insert new complaints
CREATE POLICY "Allow public insert access" ON complaints
    FOR INSERT TO anon
    WITH CHECK (true);

-- Allow anonymous users to update complaints (for officer/worker workflow)
CREATE POLICY "Allow public update access" ON complaints
    FOR UPDATE TO anon
    USING (true)
    WITH CHECK (true);

-- 2026-03-31: Add notes and proof_url columns for Enhanced Officer Dashboard
ALTER TABLE complaints ADD COLUMN IF NOT EXISTS notes TEXT;
ALTER TABLE complaints ADD COLUMN IF NOT EXISTS proof_url TEXT;

-- For India Model Workflow
ALTER TABLE complaints ADD COLUMN IF NOT EXISTS worker_id TEXT;
ALTER TABLE complaints ADD COLUMN IF NOT EXISTS rejection_reason TEXT;

-- For India Model Voice Upload Workflow
ALTER TABLE complaints ADD COLUMN IF NOT EXISTS citizen_voice_url TEXT;
ALTER TABLE complaints ADD COLUMN IF NOT EXISTS worker_voice_url TEXT;
