import icmplib #ping
import speedtest
from datetime import datetime

#hacer ping al host
def ping(host = "8.8.8.8"):
    try:
        response = icmplib.ping(host, count=4, interval=0.5)
        return {
            "host": host,
            "latency_ms": round(response.avg_rtt, 2),
            "packet_loss": response.packet_loss,
            "available": response.is_alive   
        }
    
    except Exception as e:
        return {
            "host": host,
            "latency_ms": None,
            "packet_loss": 100,
            "available": False,
            "error": str(e)
        }
        #print("Ping a", host, ":", response.avg_rtt, "ms, pérdida de paquetes:", response.packet_loss, "%, disponible:", response.is_alive)

def detectar_host_caido(host, historial_fallos, umbral = 3):
    resultado = ping(host)

    if not resultado ["available"]:
        historial_fallos[host] = historial_fallos.get(host, 0) + 1
    else:
        historial_fallos[host] = 0

    resultado["fallos_consecutivos"] = historial_fallos[host]
    resultado["estado"] = "caido" if historial_fallos[host] >= umbral else "activo"

    return resultado, historial_fallos

def medir_velocidad():
    try:
        st = speedtest.Speedtest()
        st.get_best_server()
        download = st.download() / 1_000_000  # bits/s -> Mbps
        upload = st.upload() / 1_000_000
        return {
            "timestamp": datetime.now().isoformat(),
            "servidor": st.results.server.get("host", "desconocido"),
            "download_mbps": round(download, 2),
            "upload_mbps": round(upload, 2),
            "ping_ms": round(st.results.ping, 2)
        }
    except Exception as e:
        return {
            "timestamp": datetime.now().isoformat(),
            "download_mbps": None,
            "upload_mbps": None,
            "ping_ms": None,
            "error": str(e)
        }

def generar_alerta(resultado_ping, umbral_latencia_alta=150, umbral_perdida=5):
    host = resultado_ping["host"]
    timestamp = datetime.now().isoformat()

    if resultado_ping.get("estado") == "caido":
        return {
            "host": host,
            "timestamp": timestamp,
            "severidad": "critica",
            "mensaje": f"El host {host} no responde tras múltiples intentos."
        }

    if resultado_ping.get("packet_loss", 0) >= umbral_perdida:
        return {
            "host": host,
            "timestamp": timestamp,
            "severidad": "alta",
            "mensaje": f"Pérdida de paquetes elevada en {host}: {resultado_ping['packet_loss']}%"
        }

    if resultado_ping.get("latency_ms") and resultado_ping["latency_ms"] >= umbral_latencia_alta:
        return {
            "host": host,
            "timestamp": timestamp,
            "severidad": "media",
            "mensaje": f"Latencia elevada en {host}: {resultado_ping['latency_ms']} ms"
        }

    return None

if __name__ == "__main__":
    historial = {}
    resultado, historial = detectar_host_caido("8.8.8.8", historial)
    #print(resultado)

    velocidad = medir_velocidad()
    if velocidad["download_mbps"] is not None:
        print(f"Velocidad de descarga: {velocidad['download_mbps']} Mbps")
        print(f"Velocidad de subida: {velocidad['upload_mbps']} Mbps")
        print(f"Ping al servidor de prueba: {velocidad['ping_ms']} ms")
    
    alerta = generar_alerta(resultado)
    print("Alerta:", alerta if alerta else "Sin alertas")