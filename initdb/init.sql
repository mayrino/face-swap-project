-- Initialize database schema for face swap application

-- 设置时区
SET TIMEZONE = 'Asia/Shanghai';

-- 创建 odoo 用户
CREATE USER faceswap WITH PASSWORD 'faceswap';


-- 创建 faceswap 数据库并设置所有者为 faceswap
CREATE DATABASE faceswap OWNER faceswap;



-- Connect to the faceswap database
\c faceswap;

-- Create extension if not exists
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create tasks table
CREATE TABLE IF NOT EXISTS tasks (
    id SERIAL PRIMARY KEY,
    external_id UUID DEFAULT uuid_generate_v4(),
    source_url VARCHAR(255) NOT NULL,
    target_url VARCHAR(255) NOT NULL,
    result_url VARCHAR(255),
    source_thumbnail_url VARCHAR(255),
    target_thumbnail_url VARCHAR(255),
    result_thumbnail_url VARCHAR(255),
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Index on external_id for faster lookups
CREATE INDEX IF NOT EXISTS idx_tasks_external_id ON tasks(external_id);

-- Index on status for filtering
CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);

-- Index on created_at for ordering
CREATE INDEX IF NOT EXISTS idx_tasks_created_at ON tasks(created_at);

-- Grant permissions on tables to the user
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO faceswap;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO faceswap;
GRANT ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA public TO faceswap;

-- 授予所有权限
GRANT ALL PRIVILEGES ON DATABASE faceswap TO faceswap;
