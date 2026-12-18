---
name: laptop-wifi-radio-off
description: Use when WiFi powers off by itself on Mario's laptop.
---

# WiFi que "se apaga solo" (HUAWEI FLMH-XX, Ubuntu + GNOME)

## Regla 1: distinguir apagado local de falla real, ANTES de tocar nada

En esta laptop el WiFi casi nunca falla: el sistema le ORDENA apagarse. Firmas de apagado local:

- kernel: `wlp0s20f3: deauthenticating from <BSSID> by local choice (Reason: 3=DEAUTH_LEAVING)`
- wpa_supplicant: `rfkill: WLAN soft blocked`
- NetworkManager: `rfkill: Wi-Fi now disabled by radio killswitch`

Firmas de falla real (otra ruta de diagnostico): deauth que llega DEL AP, errores/resets de `iwlwifi`, `firmware error`, `HW error`.

## Regla 2: quien apago queda registrado en NetworkManager

```
journalctl -u NetworkManager --since "3 days ago" | grep radio-control
```
El campo `pid=` identifica al actor. En esta maquina: `pid` de `gnome-shell` = interruptor de Wi-Fi/Modo avion del menu rapido; `pid` de `gsd-rfkill`/`gsd-wwan` = tecla de radio (modo avion). El pid puede ya no existir: comparar con `ps -o pid,cmd -p PID` o el arranque de la sesion.

Complementos utiles:
- `journalctl -u systemd-logind | grep -iE 'lid|suspend|hibernat'` (los mensajes `Lockdown: systemd-logind: hibernation is restricted` los genera gnome-control-center -> panel de Energia al consultar CanHibernate, NO son intentos de suspender)
- Descartar corte de energia con `uptime` (si el uptime sigue, no hubo reinicio).
- Descartar suspension: `systemctl status sleep.target suspend.target` y `/etc/systemd/logind.conf.d/` (aqui HandleLidSwitch=ignore).

Hardware: `Huawei WMI hotkeys` (input event6) trae handler `rfkill` y `gsd-media-keys` tiene activas `rfkill-static ['XF86WLAN','XF86UWB','XF86RFKill']` -> una tecla o evento espurio del EC puede tumbar la radio. `rfkill ['']` es el binding personalizado (vacio).

## Mitigacion instalada (Cerberus)

- `~/.local/bin/wifi-guardian.sh` + unit user `wifi-guardian.service`: reencia la radio si
  `nmcli -t radio wifi` = disabled; vuelca la evidencia del momento a
  `~/.hermes/logs/wifi-guardian.log`.
- **La misma unidad vigila el Bluetooth** (`rfkill list bluetooth` con `Soft blocked: yes`, o
  `bluetoothctl show` sin `Powered: yes`): desbloquea con `rfkill unblock bluetooth`,
  `bluetoothctl power on`, y reconecta los dispositivos de
  `~/.hermes/cache/bt-autoconnect` (un MAC por linea, comentarios con `#`) — el guardian de la
  bocina BT que se cae sola. Kill switch solo-BT: `touch ~/.hermes/cache/bt-guardian.off`.
- Ojo con el gate de reconexion: tras un soft block bluez reporta `Paired: no` / `Bonded: no`
  aunque la llave siga guardada, y `bluetoothctl connect <MAC>` re-empareja y conecta igual. No
  filtrar por `Paired: yes` antes de conectar: se convierte en un no-op silencioso (ya paso).
- `~/.local/bin/rfkill-monitor.sh` + `rfkill-monitor.service`: graba eventos udev rfkill en
  `~/.hermes/logs/rfkill-monitor.log` (RFKILL_STATE=1 = soft block, aplica a hci0 igual que a
  phy0).
- Kill switch temporal del guardian: `touch ~/.hermes/cache/wifi-guardian.off`.
- Ahorro de energia del WiFi desactivado: perfil de conexion `802-11-wireless.powersave disable` +
  drop-in global `/etc/NetworkManager/conf.d/default-wifi-powersave-on.conf` con
  `wifi.powersave = 2`. Aplicar en caliente: `pkexec iw dev <if> set power_save off`.

## Bluetooth: recuperar la bocina despues de un apagon de radio

El perfil y la salida por defecto los recuerda WirePlumber, no hay que rehacerlos:

```bash
rfkill list bluetooth                 # Soft blocked: yes -> rfkill unblock bluetooth
bluetoothctl power on
bluetoothctl connect <MAC>            # re-empareja aunque diga Paired: no
bluetoothctl info <MAC> | grep -iE 'connected|battery'
```

Comprobar que el audio llega de verdad al altavoz grabando su monitor (no basta con `rc=0`):
`pw-record --target bluez_output.<MAC> --format s16 --rate 16000 --channels 1 x.raw` y medir RMS.
Si el sink vuelve con `headset-head-unit` (mSBC) en vez de `a2dp-sink-sbc_xq`, cambiar con
`wpctl set-profile <card-id> 131074`; y el default se fija con el id del nodo `bluez_output.*`
(los ids `Audio/Sink/Internal` los rechaza `wpctl set-default`).

## Pitfalls

- `pkexec` en esta maquina autentica y da root sin password; usarlo para tocar `/etc`. NUNCA `sudo` (pide password interactivo).
- Los dos apagados observados (23:50 y 05:55) cayeron con la tapa cerrada y la maquina desatendida: si se repite desatendida, sospechar evento del EC/tecla de avion mas que accion del usuario.
- `nmcli con mod` cambia el perfil y persiste; no hace falta root pero si polkit de sesion activa.
- Tras reencender la radio la conexion queda un momento en `disconnected` (~20 s) antes de recuperar IP; no confundirlo con fallo.
