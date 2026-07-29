CREATE TABLE Colaborador (
    idColaborador INTEGER PRIMARY KEY,
    dni TEXT NOT NULL UNIQUE,
    nombres TEXT NOT NULL,
    apellidoPaterno TEXT NOT NULL,
    apellidoMaterno TEXT,
    fechaNacimiento TEXT,
    correo TEXT UNIQUE,
    telefono TEXT,
    fechaIngresoMainin TEXT,
    estado TEXT NOT NULL DEFAULT 'ACTIVO',
    fechaCreacion TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fechaActualizacion TEXT

);
CREATE TABLE Especialidad (
    idEspecialidad INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL UNIQUE,
    descripcion TEXT,
    estado TEXT NOT NULL DEFAULT 'ACTIVO',
    fechaCreacion TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE sqlite_sequence(name,seq);
CREATE TABLE Cargo (
    idCargo INTEGER PRIMARY KEY AUTOINCREMENT,
    idEspecialidad INTEGER NOT NULL,
    codigo TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL,
    categoria TEXT,
    descripcion TEXT,
    estado TEXT NOT NULL DEFAULT 'ACTIVO',
    fechaCreacion TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (idEspecialidad)
        REFERENCES Especialidad(idEspecialidad)
);
CREATE TABLE Cliente (
    idCliente INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL UNIQUE,
    razonSocial TEXT,
    ruc TEXT UNIQUE,
    estado TEXT NOT NULL DEFAULT 'ACTIVO',
    fechaCreacion TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE UnidadMinera (
    idUnidad INTEGER PRIMARY KEY AUTOINCREMENT,
    idCliente INTEGER NOT NULL,
    codigo TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL,
    departamento TEXT,
    provincia TEXT,
    distrito TEXT,
    estado TEXT NOT NULL DEFAULT 'ACTIVO',
    FOREIGN KEY(idCliente)
        REFERENCES Cliente(idCliente)
);
CREATE TABLE Contrato (
    idContrato INTEGER PRIMARY KEY AUTOINCREMENT,
    idCliente INTEGER NOT NULL,
    codigo TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL,
    tipoContrato TEXT NOT NULL,
    fechaInicio TEXT,
    fechaFin TEXT,
    estado TEXT NOT NULL DEFAULT 'ACTIVO',
    FOREIGN KEY(idCliente)
        REFERENCES Cliente(idCliente)
);
CREATE TABLE Proyecto (
    idProyecto INTEGER PRIMARY KEY AUTOINCREMENT,
    idContrato INTEGER NOT NULL,
    idUnidad INTEGER NOT NULL,
    codigoProyecto TEXT,
    nombre TEXT NOT NULL,
    fechaInicio TEXT,
    fechaFin TEXT,
    estado TEXT NOT NULL DEFAULT 'PLANIFICADO',
    FOREIGN KEY(idContrato)
        REFERENCES Contrato(idContrato),
    FOREIGN KEY(idUnidad)
        REFERENCES UnidadMinera(idUnidad)
);
CREATE TABLE ParticipacionProyecto(
idParticipacion INTEGER PRIMARY KEY AUTOINCREMENT,
idColaborador INTEGER NOT NULL,
idProyecto INTEGER NOT NULL,
idCargo INTEGER NOT NULL,
fechaInicio TEXT NOT NULL,
fechaFin TEXT,
diasTrabajados INTEGER,
turno TEXT,
supervisor TEXT,
observaciones TEXT,
desempeno TEXT,
estado TEXT NOT NULL DEFAULT 'ACTIVO',
fechaCreacion TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, planificador TEXT, residente TEXT, motivoSalida TEXT, calificacionTecnica INTEGER, calificacionSeguridad INTEGER, calificacionDisciplina INTEGER, recomendado TEXT,
FOREIGN KEY(idColaborador)
REFERENCES Colaborador(idColaborador),
FOREIGN KEY(idProyecto)
REFERENCES Proyecto(idProyecto),
FOREIGN KEY(idCargo)
REFERENCES Cargo(idCargo)
);
CREATE TABLE Equipo(
idEquipo INTEGER PRIMARY KEY AUTOINCREMENT,
codigo TEXT UNIQUE,
nombre TEXT NOT NULL UNIQUE,
tipoEquipo TEXT,
fabricante TEXT,
modelo TEXT,
descripcion TEXT,
estado TEXT NOT NULL DEFAULT 'ACTIVO',
fechaCreacion TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE Actividad(
idActividad INTEGER PRIMARY KEY AUTOINCREMENT,
codigo TEXT UNIQUE,
nombre TEXT NOT NULL UNIQUE,
tipoActividad TEXT,
criticidad TEXT,
descripcion TEXT,
estado TEXT NOT NULL DEFAULT 'ACTIVO',
fechaCreacion TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE HistorialActividad(
idHistorial INTEGER PRIMARY KEY AUTOINCREMENT,
idParticipacion INTEGER NOT NULL,
idActividad INTEGER NOT NULL,
idEquipo INTEGER,
fechaActividad TEXT,
horasTrabajadas REAL,
rol TEXT,
resultado TEXT,
observaciones TEXT,
FOREIGN KEY(idParticipacion)
REFERENCES ParticipacionProyecto(idParticipacion),
FOREIGN KEY(idActividad)
REFERENCES Actividad(idActividad),
FOREIGN KEY(idEquipo)
REFERENCES Equipo(idEquipo)
);
