#!/bin/bash
# Put the Sip-N-Puff firmware on the Pico in I2C-target mode (for the badge).
#
#   tools/deploy_pico.sh                     find the CIRCUITPY drive and deploy
#   tools/deploy_pico.sh /media/u/CIRCUITPY  name the drive
#   MODE=encoder tools/deploy_pico.sh        deploy but set another output_mode
#
# 1. Backs up the whole drive first (BACKUP_DIR, default ../backups/ next to
#    this repo -- the Badgeware_Tufty tree ignores it).
# 2. Copies the firmware modules from source/.
# 3. Keeps the device's own config.txt (per-device display overrides live
#    there) and only sets `output_mode`, adding the I2C TARGET keys if absent.
#    A drive with no config.txt gets the repo's.
# 4. Copies code.py last so CircuitPython reloads a complete tree.
# Libraries in lib/ are left alone: i2c_target mode needs none beyond what
# the unit already runs (i2ctarget is built into CircuitPython).
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)
SRC=$HERE/source
MODE=${MODE:-i2c_target}
DEST=${1:-}
if [ -z "$DEST" ]; then
  for m in /media/"$USER"/CIRCUITPY* /run/media/"$USER"/CIRCUITPY*; do
    [ -d "$m" ] && DEST=$m && break
  done
fi
[ -n "$DEST" ] && [ -f "$DEST/boot_out.txt" ] || {
  echo "CIRCUITPY drive not found (plug the Pico in, or pass its mount point)" >&2; exit 1; }
head -1 "$DEST/boot_out.txt"

BACKUP_DIR=${BACKUP_DIR:-$HERE/../backups}
B="$BACKUP_DIR/circuitpy-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$B" && cp -a "$DEST/." "$B/"
echo "backed up $(du -sh "$B" | cut -f1) to $B"

for f in hardware_config.py pressure_sensor.py breath_classifier.py \
         encoder_emulator.py xac_output.py display_manager.py \
         lps28_sensor.py imu_bno08x.py imu_bno055.py mouse_output.py \
         i2c_target_protocol.py i2c_target_output.py \
         mini_st7735.py diagnostic.py sip_puff_device.py; do
  cp "$SRC/$f" "$DEST/$f"
done

CFG="$DEST/config.txt"
[ -f "$CFG" ] || cp "$SRC/config.txt" "$CFG"
TMP=$(mktemp)
if grep -qE '^[[:space:]]*output_mode[[:space:]]*=' "$CFG"; then
  sed -E "s/^([[:space:]]*output_mode[[:space:]]*=[[:space:]]*)[A-Za-z_]+/\1$MODE/" "$CFG" > "$TMP"
else
  { cat "$CFG"; printf '\noutput_mode = %s\n' "$MODE"; } > "$TMP"
fi
if ! grep -qE '^[[:space:]]*i2c_target_address' "$TMP"; then
  cat >> "$TMP" <<'KEYS'

# I2C TARGET (output_mode = i2c_target) -- the badge polls an 8-byte report
i2c_target_address      = 0x42
i2c_target_sda_pin      = GP18
i2c_target_scl_pin      = GP19
i2c_target_xy_mode      = absolute
i2c_target_xy_range_deg = 30
i2c_target_xac_pulses   = false
KEYS
fi
cp "$TMP" "$CFG"; rm -f "$TMP"
grep -E '^[[:space:]]*(output_mode|i2c_target_[a-z_]+)[[:space:]]*=' "$CFG"

cp "$SRC/code.py" "$DEST/code.py"
sync
echo "deployed to $DEST (output_mode = $MODE)"
