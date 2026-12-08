-- Exécuté à la première initialisation du conteneur PostgreSQL.
-- PostGIS est activé pour les évolutions spatiales (polygones de zones, index GIST).
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
