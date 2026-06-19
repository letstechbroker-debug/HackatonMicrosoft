-- Initialize PostgreSQL database for Boletim de Ocorrência
-- This script runs on container startup

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create boletims table
CREATE TABLE IF NOT EXISTS boletins (
    id SERIAL PRIMARY KEY,
    numero_bo VARCHAR(20) UNIQUE NOT NULL,
    solicitante VARCHAR(255) NOT NULL,
    cpf VARCHAR(11) NOT NULL,
    data_hora TIMESTAMP NOT NULL,
    local VARCHAR(500) NOT NULL,
    tipo VARCHAR(50) NOT NULL,
    descricao TEXT NOT NULL,
    data_registro TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_boletins_numero_bo ON boletins(numero_bo);
CREATE INDEX IF NOT EXISTS idx_boletins_cpf ON boletins(cpf);
CREATE INDEX IF NOT EXISTS idx_boletins_data_registro ON boletins(data_registro);
CREATE INDEX IF NOT EXISTS idx_boletins_tipo ON boletins(tipo);

-- Create conversations table for chat context
CREATE TABLE IF NOT EXISTS conversations (
    id SERIAL PRIMARY KEY,
    conversation_id UUID NOT NULL UNIQUE DEFAULT uuid_generate_v4(),
    user_message TEXT NOT NULL,
    agent_response TEXT NOT NULL,
    boletim_numero_bo VARCHAR(20),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Create index on conversation_id
CREATE INDEX IF NOT EXISTS idx_conversations_id ON conversations(conversation_id);
CREATE INDEX IF NOT EXISTS idx_conversations_created_at ON conversations(created_at);

-- Create audit log table (optional, para futuro)
CREATE TABLE IF NOT EXISTS audit_log (
    id SERIAL PRIMARY KEY,
    action VARCHAR(50) NOT NULL,
    table_name VARCHAR(100) NOT NULL,
    record_id INTEGER,
    details JSONB,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Grant permissions to application user
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO boletins;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO boletins;

-- Insert sample data (opcional)
-- INSERT INTO boletins (numero_bo, solicitante, cpf, data_hora, local, tipo, descricao, data_registro)
-- VALUES ('BO-2026-0001', 'João Silva', '12345678901', NOW(), 'Rua A', 'Furto', 'Furto de celular', NOW());
