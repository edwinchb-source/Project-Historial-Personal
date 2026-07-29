from models.certificacion import Certificacion
from services.workforce_central_gateway import WorkforceCentralGateway


class ControllerCertificaciones:
    def __init__(self):
        self.modelo = Certificacion()

    @staticmethod
    def _central():
        return WorkforceCentralGateway.is_central()

    def listar(self, texto="", estado="TODOS", categoria="TODAS"):
        if self._central():
            return WorkforceCentralGateway.certifications(texto, estado, categoria)
        return self.modelo.listar(texto, estado, categoria)

    def indicadores(self):
        if self._central():
            return WorkforceCentralGateway.certification_indicators()
        return self.modelo.indicadores()

    def colaboradores(self):
        if self._central():
            return WorkforceCentralGateway.active_collaborators_for_certification()
        return self.modelo.listar_colaboradores_activos()

    def tipos(self, solo_activos=False):
        if self._central():
            return WorkforceCentralGateway.certification_types(solo_activos)
        return self.modelo.listar_tipos(solo_activos)

    def obtener(self, id_certificacion):
        if self._central():
            return WorkforceCentralGateway.certification(id_certificacion)
        return self.modelo.obtener(id_certificacion)

    def _cert_payload(self, args, kwargs):
        nombres = [
            "id_colaborador", "id_tipo", "nivel", "codigo_certificado",
            "entidad_emisora", "fecha_emision", "fecha_vencimiento",
            "observaciones", "estado_registro",
        ]
        values = dict(kwargs)
        for index, value in enumerate(args):
            if index < len(nombres):
                values[nombres[index]] = value
        return {
            "id_collaborator": int(values.get("id_colaborador")),
            "id_certification_type": int(values.get("id_tipo")),
            "level": str(values.get("nivel") or "").strip(),
            "certificate_code": str(values.get("codigo_certificado") or "").strip(),
            "issuer": str(values.get("entidad_emisora") or "").strip(),
            "issue_date": WorkforceCentralGateway._fecha_iso(values.get("fecha_emision")),
            "expiration_date": WorkforceCentralGateway._fecha_iso(values.get("fecha_vencimiento")),
            "observations": str(values.get("observaciones") or "").strip(),
            "record_status": str(values.get("estado_registro") or "ACTIVO").strip().upper(),
        }

    def registrar(self, *args, **kwargs):
        if self._central():
            WorkforceCentralGateway.create_certification(self._cert_payload(args, kwargs))
            return True
        return self.modelo.registrar(*args, **kwargs)

    def actualizar(self, *args, **kwargs):
        if self._central():
            id_certificacion = kwargs.pop("id_certificacion", None)
            remaining = list(args)
            if id_certificacion is None and remaining:
                id_certificacion = remaining.pop(0)
            WorkforceCentralGateway.update_certification(
                int(id_certificacion),
                self._cert_payload(tuple(remaining), kwargs),
            )
            return True
        return self.modelo.actualizar(*args, **kwargs)

    def desactivar(self, id_certificacion):
        if self._central():
            row = WorkforceCentralGateway.certification_raw(id_certificacion)
            payload = {
                "id_collaborator": row["id_collaborator"],
                "id_certification_type": row["id_certification_type"],
                "level": row.get("level", ""),
                "certificate_code": row.get("certificate_code", ""),
                "issuer": row.get("issuer", ""),
                "issue_date": row.get("issue_date", ""),
                "expiration_date": row.get("expiration_date", ""),
                "observations": row.get("observations", ""),
                "record_status": "INACTIVO",
            }
            WorkforceCentralGateway.update_certification(id_certificacion, payload)
            return True
        return self.modelo.desactivar(id_certificacion)

    @staticmethod
    def _type_payload(args, kwargs):
        nombres = [
            "codigo", "nombre", "categoria", "requiere_vigencia",
            "descripcion", "estado",
        ]
        values = dict(kwargs)
        for index, value in enumerate(args):
            if index < len(nombres):
                values[nombres[index]] = value
        return {
            "code": str(values.get("codigo") or "").strip().upper(),
            "name": str(values.get("nombre") or "").strip(),
            "category": str(values.get("categoria") or "").strip().upper(),
            "requires_expiration": bool(values.get("requiere_vigencia", True)),
            "description": str(values.get("descripcion") or "").strip(),
            "status": str(values.get("estado") or "ACTIVO").strip().upper(),
        }

    def registrar_tipo(self, *args, **kwargs):
        if self._central():
            WorkforceCentralGateway.create_certification_type(self._type_payload(args, kwargs))
            return True
        return self.modelo.registrar_tipo(*args, **kwargs)

    def actualizar_tipo(self, *args, **kwargs):
        if self._central():
            id_tipo = kwargs.pop("id_tipo", None)
            remaining = list(args)
            if id_tipo is None and remaining:
                id_tipo = remaining.pop(0)
            WorkforceCentralGateway.update_certification_type(
                int(id_tipo),
                self._type_payload(tuple(remaining), kwargs),
            )
            return True
        return self.modelo.actualizar_tipo(*args, **kwargs)

    def obtener_tipo(self, id_tipo):
        if self._central():
            row = WorkforceCentralGateway.certification_type_raw(id_tipo)
            return WorkforceCentralGateway._certification_type_tuple(row) if row else None
        return self.modelo.obtener_tipo(id_tipo)
