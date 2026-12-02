#!/usr/bin/env bash
# Comprobación de las magnitudes de batería que expone el teléfono de referencia (sin root).
# Uso: ./adb_comprobacion_bateria.sh [serie_o_ip:puerto]
# Requisitos: adb instalado y el teléfono conectado por ADB inalámbrico:
#   Ajustes > Opciones de desarrollador > Depuración inalámbrica > Vincular dispositivo con código
#   adb pair IP:PUERTO_DE_VINCULACION   (pide el código de 6 dígitos)
#   adb connect IP:PUERTO
# Antes de empezar: pantalla encendida con brillo fijo, modo avión desactivado según el escenario,
# teléfono SIN cable USB y con carga de al menos 80 %.
# Genera el archivo: comprobacion_bateria_<modelo>_<serie>_<fecha>.txt

set -u
DEV="${1:-}"
ADB="adb"; [ -n "$DEV" ] && ADB="adb -s $DEV"

$ADB get-state >/dev/null 2>&1 || { echo "No hay dispositivo conectado por adb."; exit 1; }

MODELO=$($ADB shell getprop ro.product.model | tr -d '\r' | tr ' ' '_')
SERIE=$($ADB get-serialno | tr -d '\r' | tr ':' '_')
FECHA=$(date +%Y%m%d_%H%M%S)
OUT="comprobacion_bateria_${MODELO}_${SERIE}_${FECHA}.txt"

sec() { echo; echo "=== $1 ===" | tee -a "$OUT"; }
run() { echo "\$ $*" >> "$OUT"; "$@" 2>&1 | tr -d '\r' >> "$OUT"; }

: > "$OUT"
echo "Comprobación de batería, generada el $(date)" >> "$OUT"

sec "Identificación"
run $ADB shell getprop ro.product.model
run $ADB shell getprop ro.product.manufacturer
run $ADB shell getprop ro.build.version.release
run $ADB shell getprop ro.build.version.sdk
run $ADB shell getprop ro.build.fingerprint
run $ADB shell getprop ro.product.cpu.abi
run $ADB shell getprop ro.config.low_ram

sec "Estado de la batería según el sistema (dumpsys battery)"
run $ADB shell dumpsys battery

sec "Salud de la batería (si el sistema la expone)"
run $ADB shell dumpsys batterystats --charged
echo "(Para el estado de salud de Samsung, anotar también el dato de la app Samsung Members.)" >> "$OUT"

sec "Archivos de la batería en sysfs (lectura sin root; los que no existan o den error no se exponen)"
for f in capacity voltage_now current_now current_avg charge_counter charge_full charge_full_design cycle_count temp status health technology; do
  echo "--- $f" >> "$OUT"
  $ADB shell "cat /sys/class/power_supply/battery/$f" 2>&1 | tr -d '\r' >> "$OUT"
done
echo "--- listado de /sys/class/power_supply" >> "$OUT"
$ADB shell "ls /sys/class/power_supply" 2>&1 | tr -d '\r' >> "$OUT"

sec "Muestreo de 10 s cada 0,1 s de corriente y voltaje (para estimar resolución y ruido)"
MUESTRAS=$($ADB shell 'for i in $(seq 1 100); do echo "$(date +%s%N) $(cat /sys/class/power_supply/battery/current_now 2>/dev/null) $(cat /sys/class/power_supply/battery/voltage_now 2>/dev/null)"; sleep 0.1; done' 2>&1 | tr -d '\r')
echo "$MUESTRAS" >> "$OUT"

echo >> "$OUT"
echo "--- Resumen del muestreo" >> "$OUT"
echo "$MUESTRAS" | awk 'NF==3 {n++; c[$2]++; v[$3]++; s+=$2; if(min==""||$2<min)min=$2; if($2>max)max=$2; ts[n]=$1}
END {
  if(n==0){print "Sin datos de corriente/voltaje legibles por este camino."; exit}
  d=0; for(k in c)d++; e=0; for(k in v)e++;
  printf "muestras=%d  valores_distintos_corriente=%d  valores_distintos_voltaje=%d\n", n, d, e;
  printf "corriente_min=%s  corriente_max=%s  corriente_media=%.1f (unidades del sistema, normalmente microamperios)\n", min, max, s/n;
  if(n>1) printf "intervalo_medio_entre_muestras_ms=%.1f (objetivo 100)\n", (ts[n]-ts[1])/(n-1)/1e6;
}' >> "$OUT"

echo
echo "Listo. Archivo generado: $OUT"
echo "Envía ese archivo para revisar qué magnitudes expone el teléfono y con qué resolución."
