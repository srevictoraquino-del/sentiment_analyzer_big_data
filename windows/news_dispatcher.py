import time
import os
import shutil  # Para mover archivos de forma segura
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import paramiko

# --- CONFIGURACIÓN DE INFRAESTRUCTURA ---
WATCH_DIR = r"Directorio a escuchar"
SENT_DIR = r"Directorio a mover una vez que se envien los archivos"
DEST_DIR = "Destino al que se enviaran los archivos"
PI_IP = "IP del servidor remoto" 
PI_USER = "Usuario del servidor remoto"
PI_PASSWORD = "solo se usa cuando no hay llaves SSH configuradas"

# Asegurar que la carpeta de 'enviados' existe en Windows
if not os.path.exists(SENT_DIR):
    os.makedirs(SENT_DIR)
    print(f"[*] Carpeta de históricos creada: {SENT_DIR}")

class IngestionHandler(FileSystemEventHandler):
    def on_created(self, event):
        if not event.is_directory and event.src_path.endswith(".json"):
            filename = os.path.basename(event.src_path)
            # Pausa de seguridad para asegurar que el archivo terminó de escribirse
            time.sleep(2) 
            self.process_and_move(event.src_path, filename)

    def process_and_move(self, local_path, filename):
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        
        try:
            print(f"[...] Conectando a Orange Pi...")
            # Si usas llaves, quita el parámetro 'password'
            ssh.connect(PI_IP, username=PI_USER) 
            
            sftp = ssh.open_sftp()
            remote_path = os.path.join(DEST_DIR, filename).replace("\\", "/")
            
            print(f"[▲] Enviando {filename} a la Orange Pi...")
            sftp.put(local_path, remote_path)
            sftp.close()
            ssh.close()
            
            # LÓGICA DE MOVIMIENTO LOCAL
            dest_path = os.path.join(SENT_DIR, filename)
            
            # Si el archivo ya existe en 'sent', lo borramos para no causar error al mover
            if os.path.exists(dest_path):
                os.remove(dest_path)
                
            shutil.move(local_path, dest_path)
            print(f"[OK] {filename} migrado y movido a /sent local.")
            
        except Exception as e:
            print(f"[ERROR] Falló la migración de {filename}: {e}")

if __name__ == "__main__":
    event_handler = IngestionHandler()
    observer = Observer()
    observer.schedule(event_handler, WATCH_DIR, recursive=False)
    
    print(f"--- Dispatcher con Archivador Activo ---")
    print(f"Origen: {WATCH_DIR} -> Destino: {SENT_DIR}")
    
    observer.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()