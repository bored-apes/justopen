# zones shows the time around the world; zones Asia/Kolkata picks others. Set O_ZONES=(...) to keep yours
(( ${+O_ZONES} )) || typeset -ga O_ZONES=(America/Los_Angeles America/New_York Europe/London Europe/Berlin Asia/Kolkata Asia/Tokyo Australia/Sydney)
zones() {
  local z; for z in ${@:-$O_ZONES}; do
    [[ -e /usr/share/zoneinfo/$z ]] || { print -u2 "no such place: $z (like Asia/Kolkata)"; continue }
    printf '%-16s %s\n' "${${z:t}//_/ }" "$(TZ=$z date '+%H:%M  %a %d %b')"
  done
}
