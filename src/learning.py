"""Funciones pequeñas para enseñar entrada → decisión → resultado → prueba."""
from datetime import date,timedelta

def oportunidad_suero(exantema,muestra):
    """Criterio temporal docente; no certifica muestra adecuada ni diagnóstico."""
    if not exantema or not muestra:
        return {'dias':None,'estado':'sin_dato','accion':'Completar la fecha faltante.'}
    inicio=date.fromisoformat(exantema)
    toma=date.fromisoformat(muestra)
    dias=(toma-inicio).days
    if dias<0:
        return {'dias':dias,'estado':'revisar_fecha','accion':'Verificar cronología; no descartar automáticamente.'}
    if dias<=30:
        return {'dias':dias,'estado':'en_ventana','accion':'Revisar calidad y requisitos de laboratorio.'}
    return {'dias':dias,'estado':'fuera_ventana','accion':'Revisar con el equipo de laboratorio.'}

def ventanas_sarampion(exantema):
    """Referencia: INS protocolo v06; ventanas expresadas en días calendario."""
    d=date.fromisoformat(exantema)
    return dict(exposicion_inicio=str(d-timedelta(days=21)),exposicion_fin=str(d-timedelta(days=7)),transmisibilidad_inicio=str(d-timedelta(days=4)),transmisibilidad_fin=str(d+timedelta(days=4)),secundarios_inicio=str(d+timedelta(days=3)),secundarios_fin=str(d+timedelta(days=25)))

def compatibilidad(fuente,receptor,contacto):
    """La compatibilidad temporal es una hipótesis, nunca transmisión probada."""
    a=date.fromisoformat(fuente);b=date.fromisoformat(receptor);c=date.fromisoformat(contacto)
    return -4<=(c-a).days<=4 and 7<=(b-c).days<=21
