# cmake -DOUT=build_id.c -DSRC=rinc-folder -P buildid.cmake: this build's id (when it was built), for
# rinc_buildId (apps' cached images, docs/spec/apps.md#compiled-apps, from another build are compiled
# again); and rinc_version, what /sys/version.txt and rinc -version say: Rinc's commit and Rio's (lib/rio),
# each with a + if built with changes not committed, and when it was built (UTC)
string(TIMESTAMP built "%Y-%m-%dT%H:%M:%SZ" UTC)
set(sha_rinc "unknown")
set(sha_rio "unknown")
find_program(GIT git)
if(GIT AND SRC)
  foreach(part rinc rio)
    set(dir ${SRC})
    if(part MATCHES "^rio$")
      set(dir ${SRC}/lib/rio)
    endif()
    execute_process(COMMAND ${GIT} -C ${dir} rev-parse --short=7 HEAD OUTPUT_VARIABLE sha OUTPUT_STRIP_TRAILING_WHITESPACE
                    RESULT_VARIABLE failed ERROR_QUIET)
    if(NOT failed AND sha)
      # (a + for changes not committed: tracked files only, so build folders inside don't count)
      execute_process(COMMAND ${GIT} -C ${dir} status --porcelain --untracked-files=no --ignore-submodules=dirty
                      OUTPUT_VARIABLE changed OUTPUT_STRIP_TRAILING_WHITESPACE ERROR_QUIET)
      if(changed)
        set(sha "${sha}+")
      endif()
      set(sha_${part} ${sha})
    endif()
  endforeach()
endif()
set(text "const char rinc_buildId[] = \"${built}\";\nconst char rinc_version[] = \"rinc ${sha_rinc}\\nrio ${sha_rio}\\nbuilt ${built}\\n\";\n")
file(WRITE ${OUT} "${text}")
