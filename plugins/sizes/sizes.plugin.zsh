# sizes shows what takes up space here, biggest last; sizes <folder>; newest and oldest list files by age
sizes() { ( cd -- "${1:-.}" && du -sh -- *(DN) 2>/dev/null | sort -h | tail -${2:-25} ) }
newest() { local -a all=(${1:-.}/**/*(.Nom[1,20])); (( $#all )) && ls -ltT -- $all 2>/dev/null || ls -lt -- $all }
oldest() { local -a all=(${1:-.}/**/*(.NOm[1,20])); (( $#all )) && ls -lt -- $all }
