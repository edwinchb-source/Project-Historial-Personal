from datetime import datetime
from models.conexion import Conexion


def migrar():
    conexion = Conexion().conectar()
    try:
        cursor = conexion.cursor()
        cursor.executescript("""
            PRAGMA foreign_keys=ON;
            CREATE TABLE IF NOT EXISTS TipoCertificacion (
                idTipoCertificacion INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo TEXT NOT NULL UNIQUE,
                nombre TEXT NOT NULL,
                categoria TEXT NOT NULL,
                requiereVigencia INTEGER NOT NULL DEFAULT 1,
                descripcion TEXT,
                estado TEXT NOT NULL DEFAULT 'ACTIVO',
                fechaCreacion TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS CertificacionColaborador (
                idCertificacionColaborador INTEGER PRIMARY KEY AUTOINCREMENT,
                idColaborador INTEGER NOT NULL,
                idTipoCertificacion INTEGER NOT NULL,
                nivel TEXT,
                codigoCertificado TEXT,
                entidadEmisora TEXT,
                fechaEmision TEXT,
                fechaVencimiento TEXT,
                observaciones TEXT,
                estadoRegistro TEXT NOT NULL DEFAULT 'ACTIVO',
                fechaCreacion TEXT NOT NULL,
                fechaActualizacion TEXT NOT NULL,
                FOREIGN KEY (idColaborador) REFERENCES Colaborador(idColaborador),
                FOREIGN KEY (idTipoCertificacion) REFERENCES TipoCertificacion(idTipoCertificacion)
            );
            CREATE INDEX IF NOT EXISTS idx_cert_colaborador ON CertificacionColaborador(idColaborador);
            CREATE INDEX IF NOT EXISTS idx_cert_tipo ON CertificacionColaborador(idTipoCertificacion);
            CREATE INDEX IF NOT EXISTS idx_cert_vencimiento ON CertificacionColaborador(fechaVencimiento);
        """)
        conexion.commit()
        print("Migración de certificaciones: OK")
    finally:
        conexion.close()


if __name__ == "__main__":
    migrar()
