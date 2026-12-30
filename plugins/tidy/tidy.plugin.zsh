# leftovers finds node_modules, build and cache folders under here and shows their size; leftovers trash moves them to the Trash
leftovers() {
  local -a found=("${(@0)$(command find . -maxdepth 6 -type d \( -name node_modules -o -name .venv -o -name __pycache__ -o -name .next -o -name .turbo \
    -o -name .pytest_cache -o -name .gradle -o -name .parcel-cache \) -prune -print0 2>/dev/null)}")
  found=(${found:#})
  (( $#found )) || { print 'nothing left over here'; return 0 }
  du -sh -- "${found[@]}" | sort -h
  [[ $1 == trash ]] || { print "\n$#found folders. They come back when a project is built again. To remove them:  leftovers trash"; return 0 }
  read -q "?Move these $#found folders to the Trash? [y/N] " || { print; return 1 }
  print; o trash "${found[@]}"
}
