cmake_minimum_required(VERSION 3.13)

# Rinc OS. One project, two builds:
#   RINC_PLATFORM=rp2350   the Adafruit Fruit Jam, with the Pico SDK (the default when PICO_SDK_PATH is set)
#   RINC_PLATFORM=desktop  a native build, for working on the shared code and apps
# RIO_DIR picks the rio checkout: the lib/rio submodule by default, or a working copy while developing both.
set(RIO_DIR ${CMAKE_CURRENT_LIST_DIR}/lib/rio CACHE PATH "rio checkout to build against")
if(NOT PICO_SDK_PATH AND DEFINED ENV{PICO_SDK_PATH})
  set(PICO_SDK_PATH $ENV{PICO_SDK_PATH})
endif()
if(NOT RINC_PLATFORM)
  if(PICO_SDK_PATH)
    set(RINC_PLATFORM rp2350)
  else()
    set(RINC_PLATFORM desktop)
  endif()
endif()
set(RINC_PLATFORM ${RINC_PLATFORM} CACHE STRING "rp2350 or desktop")

if(RINC_PLATFORM STREQUAL rp2350)
  set(PICO_BOARD adafruit_fruit_jam CACHE STRING "Board type")
  set(PICO_PIO_USB_PATH ${CMAKE_CURRENT_LIST_DIR}/lib/Pico-PIO-USB) # USB host on the USB-A ports
  include(${PICO_SDK_PATH}/external/pico_sdk_import.cmake)
endif()

# with MSVC, the static C runtime: one self-contained exe (other compilers ignore this; it has to come
# before project(), which is also before MSVC is known)
cmake_policy(SET CMP0091 NEW)
set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
project(rinc C CXX ASM)
set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
  set(CMAKE_BUILD_TYPE Release)
endif()
if(RINC_PLATFORM STREQUAL rp2350)
  pico_sdk_init()
endif()

include(${RIO_DIR}/library.cmake)
# the most host procs a vm holds, on every Rinc (rio_MAX_FFI, below; tools/web.py's too):
# the pc test fails if rinc registers more
set(RINC_MAX_FFI 92)
# rio's fixed caps, the same on every Rinc (the Fruit Jam's, MCU-sized, but room for Rinc's host procs),
# so an app behaves the same everywhere: its log lines and error texts as long, say. And the room a compile keeps
# for the compiler's header (rio_COMPILER_ROOM): the board's, a bit over, so a compile's tables and string pool
# fall alike on every Rinc, and an app that compiles on one compiles on all (a 64-bit desktop's header is in the vm)
set(RINC_COMPILER_ROOM 4736)
target_compile_definitions(riocore PUBLIC rio_SMALL rio_MAX_FFI=${RINC_MAX_FFI} rio_COMPILER_ROOM=${RINC_COMPILER_ROOM})
# board speed on the desktop and the web (plans/board-speed.md): rio counts each instruction it runs
if(NOT RINC_PLATFORM STREQUAL rp2350)
  target_compile_definitions(riocore PUBLIC rio_METER)
endif()
# the build's id (rinc_buildId): made again with every build, so another build's cached app images go; and
# rinc_version (/sys/version.txt, rinc -version): Rinc's and Rio's commits, and when it was built
set(RINC_BUILD_ID ${CMAKE_BINARY_DIR}/build_id.c)
execute_process(COMMAND ${CMAKE_COMMAND} -DOUT=${RINC_BUILD_ID} -DSRC=${CMAKE_CURRENT_LIST_DIR} -P ${CMAKE_CURRENT_LIST_DIR}/tools/buildid.cmake)
add_custom_target(rinc_build_id COMMAND ${CMAKE_COMMAND} -DOUT=${RINC_BUILD_ID} -DSRC=${CMAKE_CURRENT_LIST_DIR} -P ${CMAKE_CURRENT_LIST_DIR}/tools/buildid.cmake
                  BYPRODUCTS ${RINC_BUILD_ID})
# Rinc's library (library/*.rio), built in: what an app imports when the card hasn't its own (tools/library.cmake)
file(GLOB_RECURSE RINC_LIBS ${CMAKE_CURRENT_LIST_DIR}/library/*.rio) # (its folders' too: library/ui/...)
set(RINC_LIBRARY ${CMAKE_BINARY_DIR}/library.c)
add_custom_command(OUTPUT ${RINC_LIBRARY}
  COMMAND ${CMAKE_COMMAND} -DLIB=${CMAKE_CURRENT_LIST_DIR}/library -DOUT=${RINC_LIBRARY} -P ${CMAKE_CURRENT_LIST_DIR}/tools/library.cmake
  DEPENDS ${RINC_LIBS} tools/library.cmake VERBATIM)
# (pc.rio, the pc module every app sees, is built in through src/core/pc_host.h, which rinc -H makes)
add_library(rinccore STATIC src/core/rinc.c src/core/console.c src/core/font.c src/core/audio.c src/core/png.c src/core/zip.c ${RINC_BUILD_ID} ${RINC_LIBRARY})
add_dependencies(rinccore rinc_build_id)
target_include_directories(rinccore PUBLIC src/core)
target_link_libraries(rinccore PUBLIC riocore)
if(NOT MSVC)
  target_compile_options(rinccore PRIVATE -Wall -Wextra)
endif()

if(RINC_PLATFORM STREQUAL rp2350)
  option(RINC_RIO_IN_RAM "run rio's interpreter loop from SRAM instead of flash" ON)
  if(RINC_RIO_IN_RAM)
    target_compile_definitions(riocore PRIVATE rio_HOT_SECTION=".time_critical.rio")
  endif()
  target_compile_definitions(rinccore PRIVATE rinc_HOT_SECTION=".time_critical.rinc") # the sound mixer, in RAM
  target_compile_definitions(rinccore PRIVATE rinc_HOST_FOLDER=1) # (no app run from a host's files there)
  target_compile_definitions(rinccore PRIVATE rinc_VERSION_ROOM=0) # (no export's lines after the version there: /sys/version.txt, Rinc's alone)
  target_compile_definitions(rinccore PRIVATE rinc_INTERP) # (transformed blits' rows through the interpolators)
  target_link_libraries(rinccore PRIVATE hardware_interp_headers)
  # video.c: HDMI out through the HSTX, on core 1. keyboard.c: TinyUSB's host stack over PIO-USB, its
  # sources compiled here (tinyusb_host would turn the native port into a host too: it stays a device,
  # for the serial port); tusb_config.h in src/rp2350 configures both
  set(TUSB ${PICO_SDK_PATH}/lib/tinyusb/src)
  # the firmware's bundle (docs/spec/apps.md#bundles): none by default, as on the desktop and the web: the
  # apps and help texts go on the SD card (tools/install.py). A firmware can still carry apps, such as a
  # game of its own: RINC_BUNDLE's .rio files (the card's apps of the same names take their place), and
  # RINC_HOME the one home means
  set(RINC_BUNDLE "" CACHE STRING "the firmware's apps, their .rio files, separated by | (none by default)")
  set(RINC_HOME "" CACHE STRING "the firmware's home app, by name (by default the only app, else one named home)")
  # and its help texts, for the help app: each name=folder's Markdown, as help/<name>/... (on the card by
  # default, in /rinc/help: rinc=docs|rio=lib/rio/docs, say)
  set(RINC_HELP "" CACHE STRING
    "the firmware's help texts: name=folder pairs, separated by |, each folder's .md files (none by default)")
  string(REPLACE "|" ";" bundleApps "${RINC_BUNDLE}")
  set(helpDocs "") # (so the bundle is made again when a help text changes: the apps' own, and the rest)
  foreach(app ${bundleApps})
    get_filename_component(dir "${app}" DIRECTORY)
    file(GLOB_RECURSE more "${dir}/help/*.md" "${dir}/parts/*.rio") # (and its other files: system apps' parts)
    list(APPEND helpDocs ${more})
  endforeach()
  string(REPLACE "|" ";" helpSets "${RINC_HELP}")
  foreach(set ${helpSets})
    string(REGEX REPLACE "^[^=]*=" "" dir "${set}")
    file(GLOB_RECURSE more "${dir}/*.md")
    list(APPEND helpDocs ${more})
  endforeach()
  set(bundle ${CMAKE_CURRENT_BINARY_DIR}/bundle.c)
  add_custom_command(OUTPUT ${bundle}
    COMMAND ${CMAKE_COMMAND} "-DAPPS=${RINC_BUNDLE}" "-DHELP=${RINC_HELP}" -DHOME=${RINC_HOME} -DOUT=${bundle} -P ${CMAKE_CURRENT_LIST_DIR}/tools/bundle.cmake
    DEPENDS ${bundleApps} ${helpDocs} tools/bundle.cmake VERBATIM)
  add_executable(rinc ${bundle} src/rp2350/main.c src/rp2350/video.c src/rp2350/keyboard.c src/rp2350/audio.c src/rp2350/hdmi_packet.c src/rp2350/gamepad.c src/rp2350/sd.c
    lib/fatfs/ff.c lib/fatfs/ffunicode.c
    ${TUSB}/host/usbh.c ${TUSB}/host/hub.c ${TUSB}/class/hid/hid_host.c ${TUSB}/class/msc/msc_host.c ${TUSB}/portable/raspberrypi/pio_usb/hcd_pio_usb.c)
  target_include_directories(rinc BEFORE PRIVATE src/rp2350 lib/fatfs) # (sd.c: the SD card, through FatFs)
  target_compile_definitions(rinc PRIVATE PICO_STACK_SIZE=0x1000 PICO_CORE1_STACK_SIZE=0x4c0 PICO_HEAP_SIZE=0) # (no heap: nothing calls malloc, see main.c; core 1's stack: 776 bytes at most, fw:video says (audiobench's 16 voices at 48000, an angled list and the overlay too), so its 4 KB has room for an angled colour list's steps)
  pico_generate_pio_header(rinc ${CMAKE_CURRENT_LIST_DIR}/src/rp2350/i2s.pio) # audio.c: sound out of the 3.5 mm jack
  target_link_libraries(rinc PRIVATE rinccore pico_stdlib pico_multicore hardware_dma hardware_irq hardware_clocks hardware_pio hardware_i2c hardware_spi hardware_watchdog
    tinyusb_pico_pio_usb)
  pico_enable_stdio_usb(rinc 1)  # the REPL talks over USB serial
  pico_enable_stdio_uart(rinc 0)
  # PIO-USB keeps its code in RAM; GCC's copies of a function for each constant argument (three of the packet
  # encoder: 5.6 KB) cost RAM for no speed that matters (the PIO times the bits), so there's one of each
  file(GLOB rinc_pioUsbSources ${PICO_PIO_USB_PATH}/src/*.c)
  set_source_files_properties(${rinc_pioUsbSources} PROPERTIES COMPILE_OPTIONS "-fno-ipa-cp-clone")
  # a few things the SDK puts in RAM kept in flash instead (src/rp2350/link: code run once, and libgcc's)
  pico_add_linker_script_override_path(rinc ${CMAKE_CURRENT_LIST_DIR}/src/rp2350/link GLOB_FILES)
  option(RINC_NO_JIT "a firmware without the JIT: apps run as bytecode alone, to time the bytecode itself" OFF)
  if(RINC_NO_JIT)
    target_compile_definitions(rinc PRIVATE RINC_NO_JIT)
  endif()
  pico_add_extra_outputs(rinc)   # rinc.uf2, to drop on the board in BOOT mode
  # cmake --build build --target flash: picotool reboots a running rinc (or anything else built with
  # USB stdio) into BOOT mode over USB, writes rinc, and starts it. A board that isn't answering on USB
  # needs BOOT + RESET by hand first.
  if(TARGET picotool)
    add_custom_target(flash COMMAND picotool load -f -x $<TARGET_FILE:rinc> DEPENDS rinc USES_TERMINAL)
  endif()
else()
  add_executable(rinc src/desktop/main.c src/desktop/files.c src/desktop/about.c src/desktop/board.c ${RIO_DIR}/src/header.c) # (header.c: rinc -H)
  # A Rinc's tools, after its program in its file, not compiled in (tools/tools.cmake, after each link), so
  # rinc -export copies the program alone and a game doesn't carry them: for rinc -setup-board
  # (src/desktop/board.c), the Fruit Jam's firmware and the card's files with it (tools/boardsetup.cmake: the
  # system apps, the library and the docs), so a board's set up from here with nothing else (CI builds it
  # in from the board's job); and the web players, below
  set(toolArgs "")
  set(toolFiles "")
  set(RINC_BOARD_UF2 "" CACHE FILEPATH "the Fruit Jam's rinc.uf2 to build in, for rinc -setup-board")
  if(RINC_BOARD_UF2)
    get_filename_component(uf2 ${RINC_BOARD_UF2} ABSOLUTE BASE_DIR ${CMAKE_CURRENT_LIST_DIR})
    file(GLOB_RECURSE boardCard ${CMAKE_CURRENT_LIST_DIR}/system/* ${CMAKE_CURRENT_LIST_DIR}/library/*.rio ${CMAKE_CURRENT_LIST_DIR}/docs/*.md ${RIO_DIR}/docs/*.md)
    set(boardZip ${CMAKE_CURRENT_BINARY_DIR}/board-setup/board-files.zip)
    add_custom_command(OUTPUT ${boardZip}
      COMMAND ${CMAKE_COMMAND} -DROOT=${CMAKE_CURRENT_LIST_DIR} -DRIO=${RIO_DIR} -DSTAGE=${CMAKE_CURRENT_BINARY_DIR}/board-setup
        -P ${CMAKE_CURRENT_LIST_DIR}/tools/boardsetup.cmake
      DEPENDS ${boardCard} tools/boardsetup.cmake VERBATIM)
    add_custom_target(rinc_board_files DEPENDS ${boardZip})
    add_dependencies(rinc rinc_board_files)
    list(APPEND toolArgs -DUF2=${uf2} -DCARD=${boardZip})
    list(APPEND toolFiles ${uf2} ${boardZip})
  endif()
  if(WIN32 AND (MSVC OR MINGW)) # (its icon in Explorer and the taskbar: tools/icon.py)
    target_sources(rinc PRIVATE src/desktop/rinc.rc)
  endif()
  target_link_libraries(rinc PRIVATE rinccore)
  target_include_directories(rinc PRIVATE src/desktop) # (desktop_host.h: the desktop module, desktop.rio)
  find_package(Threads REQUIRED) # (board setup from an app: its steps on a thread of their own)
  target_link_libraries(rinc PRIVATE Threads::Threads)
  # the window: SDL3, built from source here and linked in statically, for a single binary
  option(RINC_SDL "a window, through SDL3 (off: headless only)" ON)
  if(RINC_SDL)
    include(FetchContent)
    set(SDL_SHARED OFF CACHE BOOL "" FORCE)
    set(SDL_STATIC ON CACHE BOOL "" FORCE)
    set(SDL_TEST_LIBRARY OFF CACHE BOOL "" FORCE)
    foreach(off CAMERA HAPTIC SENSOR POWER DIALOG TRAY GPU)
      set(SDL_${off} OFF CACHE BOOL "" FORCE)
    endforeach()
    FetchContent_Declare(SDL3
      URL https://github.com/libsdl-org/SDL/releases/download/release-3.4.16/SDL3-3.4.16.tar.gz
      URL_HASH SHA256=7322236cd12090c3eb40b9728be4d49c76f66ad17d04369584d4ecad5cf77c68)
    FetchContent_MakeAvailable(SDL3)
    target_link_libraries(rinc PRIVATE SDL3::SDL3-static)
    target_compile_definitions(rinc PRIVATE rinc_SDL=1)
  endif()
  # rinc -web: the web players built in, gzipped (python tools/web.py --wasm=rinc.wasm
  # --wasm-full=rinc-full.wasm; CI builds them), so making a page needs neither zig nor Python. A page gets
  # the VM-only player, unless an app runs Rio itself (pc.rio*): then the one with the compiler
  set(RINC_WEB_WASM "" CACHE FILEPATH "VM-only rinc.wasm to build in, for rinc -web")
  set(RINC_WEB_WASM_FULL "" CACHE FILEPATH "rinc-full.wasm (with the compiler) to build in, for rinc -web")
  if(RINC_WEB_WASM)
    get_filename_component(wasm ${RINC_WEB_WASM} ABSOLUTE BASE_DIR ${CMAKE_CURRENT_LIST_DIR}) # (relative: to the source)
    list(APPEND toolArgs -DWASM=${wasm})
    list(APPEND toolFiles ${wasm})
    if(RINC_WEB_WASM_FULL)
      get_filename_component(full ${RINC_WEB_WASM_FULL} ABSOLUTE BASE_DIR ${CMAKE_CURRENT_LIST_DIR})
      list(APPEND toolArgs -DWASM_FULL=${full})
      list(APPEND toolFiles ${full})
    endif()
    set(page ${CMAKE_CURRENT_BINARY_DIR}/web_page.c) # (the page around them: small, compiled in)
    add_custom_command(OUTPUT ${page}
      COMMAND ${CMAKE_COMMAND} -DPAGE=${CMAKE_CURRENT_LIST_DIR}/src/web/page.html -DOUT=${page} -P ${CMAKE_CURRENT_LIST_DIR}/tools/embed.cmake
      DEPENDS src/web/page.html tools/embed.cmake)
    target_sources(rinc PRIVATE ${page})
    target_compile_definitions(rinc PRIVATE rinc_WEB=1)
  endif()
  if(toolArgs) # (after each link, the tools after the program; linked again when any of them changes)
    add_custom_command(TARGET rinc POST_BUILD
      COMMAND ${CMAKE_COMMAND} -DEXE=$<TARGET_FILE:rinc> -DSTAGE=${CMAKE_CURRENT_BINARY_DIR}/rinc-tools ${toolArgs} -P ${CMAKE_CURRENT_LIST_DIR}/tools/tools.cmake
      VERBATIM)
    set_property(TARGET rinc APPEND PROPERTY LINK_DEPENDS ${toolFiles} ${CMAKE_CURRENT_LIST_DIR}/tools/tools.cmake)
  endif()

  # tests: every app runs headless for a few seconds; an app exported runs the same; with the web
  # player, a page gets made
  enable_testing()
  file(GLOB apps ${CMAKE_CURRENT_LIST_DIR}/apps/*.rio ${CMAKE_CURRENT_LIST_DIR}/apps/*/*.rio) # (an app of one file, or a folder's main one)
  foreach(app ${apps})
    get_filename_component(dir ${app} DIRECTORY)
    get_filename_component(folder ${dir} NAME)
    get_filename_component(name ${app} NAME_WE)
    if(NOT folder STREQUAL "apps" AND NOT folder STREQUAL name)
      continue() # (a folder app's other files)
    endif()
    get_filename_component(name ${app} NAME_WE)
    add_test(NAME app_${name} COMMAND rinc ${app} -frames 180 -o ${CMAKE_CURRENT_BINARY_DIR}/${name}.ppm
             -data ${CMAKE_CURRENT_BINARY_DIR}/app-data) # (storage of the tests' own: speed writes its save files)
  endforeach()
  # the built-in apps: home runs, and the console, typed at, runs Rio and its commands
  # storage in a folder of the tests' own (never the user's): apps installed there, then run by name
  set(data ${CMAKE_CURRENT_BINARY_DIR}/test-data)
  add_test(NAME install_clear COMMAND ${CMAKE_COMMAND} -E rm -rf ${data}) # (each run from nothing)
  add_test(NAME install COMMAND rinc -data ${data} -install ${CMAKE_CURRENT_LIST_DIR}/system/home/home.rio
    ${CMAKE_CURRENT_LIST_DIR}/system/console/console.rio ${CMAKE_CURRENT_LIST_DIR}/system/edit/edit.rio ${CMAKE_CURRENT_LIST_DIR}/apps/hello.rio)
  set_tests_properties(install PROPERTIES DEPENDS install_clear)
  add_test(NAME app_by_name COMMAND rinc -data ${data} -app hello -frames 2)
  set_tests_properties(app_by_name PROPERTIES DEPENDS install PASS_REGULAR_EXPRESSION "drawn at")
  add_test(NAME app_home COMMAND rinc -data ${data} -frames 30)
  set_tests_properties(app_home PROPERTIES DEPENDS install)
  add_test(NAME app_console COMMAND rinc -data ${data} -app console -frames 60
    -type "x := 6 * 7\\nsq :: proc(n: Int) -> Int\\nreturn n * n\\n\\x08\\x08end\\nsq(x)\\nnope\\nls\\n") # (end after its indent's backspaced: still end)
  set_tests_properties(app_console PROPERTIES DEPENDS install PASS_REGULAR_EXPRESSION "1764[\r\n]+> nope[\r\n]+1:1: undefined name")
  # a struct typed in the console: room for its fields beside pc's (which once filled the session's tables;
  # then left room for 3, lost to a compiler header 32 bytes bigger): 16 of them
  add_test(NAME app_console_struct COMMAND rinc -data ${data} -app console -frames 60
    -type "P :: struct\\na, b, c, d, e, f, g, h, i, j, k, l, m, n, o, q: Int\\n\\x08\\x08end\\np := P{a = 1, b = 20, q = 300}\\np.a + p.b + p.q\\n")
  set_tests_properties(app_console_struct PROPERTIES DEPENDS install PASS_REGULAR_EXPRESSION "(^|[\r\n])321[\r\n]")
  # a library tried in the console: its import typed, its names there after (as the session's loader finds it)
  add_test(NAME app_console_import COMMAND rinc -data ${data} -app console -frames 60 -type "import clip\\nclip.KEEP + 1\\n")
  set_tests_properties(app_console_import PROPERTIES DEPENDS install PASS_REGULAR_EXPRESSION "(^|[\r\n])9[\r\n]")
  # the console's line editing: Ctrl+A to the line's start, Ctrl+E to its end (a terminal's bytes, 1 and 5:
  # Ctrl with a letter, as pc.key gives it, the letter with Ctrl's bit); Ctrl+C drops what's typed
  add_test(NAME app_console_keys COMMAND rinc -data ${data} -app console -frames 60
    -type "+20\\x0110\\x05\\n99\\x03")
  set_tests_properties(app_console_keys PROPERTIES DEPENDS install PASS_REGULAR_EXPRESSION "(^|[\r\n])30[\r\n]")
  # the editor: a new app (Ctrl+N), typed, an undo (Ctrl+Z), then saved as t1 and run (F5); t1 from a run
  # before taken away first (with its compiled image and hint: kept, they changed how quickly it started, and
  # so where the typed keys landed)
  add_test(NAME app_edit_clean COMMAND ${CMAKE_COMMAND} -E rm -rf ${data}/projects/t1 ${data}/cache/rinc/projects/t1.rioi)
  set_tests_properties(app_edit_clean PROPERTIES DEPENDS install)
  add_test(NAME app_edit COMMAND rinc -data ${data} -app edit -frames 200
    -type "\\e\\x0elog(1)\\x1alog(6 * 7 + 1000)\\x1b[15~t1\\n") # (\x1b[15~: F5, Edit's run)
  set_tests_properties(app_edit PROPERTIES DEPENDS "install;app_edit_clean" PASS_REGULAR_EXPRESSION "(^|[\r\n])1042[\r\n]")
  # the editor's parts on their own, without the app: its dev/test.rio includes them, run in its dev
  # folder as edit/dev/test, as on the board (run edit/dev/test in the console)
  add_test(NAME edit_parts_setup COMMAND ${CMAKE_COMMAND} -E copy ${CMAKE_CURRENT_LIST_DIR}/system/edit/dev/test.rio ${data}/apps/edit/dev/test.rio)
  set_tests_properties(edit_parts_setup PROPERTIES DEPENDS install)
  add_test(NAME edit_parts COMMAND rinc -data ${data} -app edit/dev/test -frames 1)
  set_tests_properties(edit_parts PROPERTIES DEPENDS edit_parts_setup PASS_REGULAR_EXPRESSION "all edit tests passed")
  # an app's own files by relative path (tests/ownfiles: a picture and its source), installed and as a project
  add_test(NAME own_files_setup COMMAND ${CMAKE_COMMAND} -E copy_directory ${CMAKE_CURRENT_LIST_DIR}/tests/ownfiles ${data}/apps/ownfiles)
  add_test(NAME own_files_project_setup COMMAND ${CMAKE_COMMAND} -E copy_directory ${CMAKE_CURRENT_LIST_DIR}/tests/ownfiles ${data}/projects/ownfiles)
  set_tests_properties(own_files_setup own_files_project_setup PROPERTIES DEPENDS install)
  add_test(NAME own_files COMMAND rinc -data ${data} -app ownfiles -frames 1)
  add_test(NAME own_files_project COMMAND rinc -data ${data} -app ownfiles+ -frames 1)
  set_tests_properties(own_files PROPERTIES DEPENDS own_files_setup PASS_REGULAR_EXPRESSION "own files read by relative path")
  set_tests_properties(own_files_project PROPERTIES DEPENDS own_files_project_setup PASS_REGULAR_EXPRESSION "own files read by relative path")
  # help texts: bundled with -docs, listed and read by an app (dir("help:"), help:name, which can't be written); and the help app runs
  set(helps ${CMAKE_CURRENT_BINARY_DIR}/helps-game${CMAKE_EXECUTABLE_SUFFIX})
  add_test(NAME export_help COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/helps.rio -docs rinc=${CMAKE_CURRENT_LIST_DIR}/docs -export ${helps})
  add_test(NAME export_help_runs COMMAND ${helps} -frames 1 -data ${CMAKE_CURRENT_BINARY_DIR}/helps-data)
  set_tests_properties(export_help_runs PROPERTIES DEPENDS export_help PASS_REGULAR_EXPRESSION "rinc/SUMMARY true # Summary[\r\n]+true -1 -1 -1[\r\n]")
  # colors: moved over them (up, down into the hues, across, to the other half and back), then a color
  # picked with nothing waiting for it
  add_test(NAME app_colors COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/system/colors/colors.rio -frames 60
    -data ${CMAKE_CURRENT_BINARY_DIR}/colors-data -type "\\x1b[A\\x1b[B\\x1b[B\\x1b[B\\x1b[C\\t\\t \\x1b[Z\\n")
  # -hold: buttons held in the frames it names
  # the synth: notes made into samples (their pitch and loudness), then played (what's mixed)
  # pc.Field: a line of text edited as a text box is (pc.rio)
  add_test(NAME field COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/field.rio -frames 1)
  set_tests_properties(field PROPERTIES PASS_REGULAR_EXPRESSION "field tests passed")
  # clip (library/clip.rio): the clipboard apps share, on the card: by kind, text beside, the last few kept
  add_test(NAME clip COMMAND rinc -data ${CMAKE_CURRENT_BINARY_DIR}/clip-work ${CMAKE_CURRENT_LIST_DIR}/tests/clip.rio -frames 1)
  set_tests_properties(clip PROPERTIES PASS_REGULAR_EXPRESSION "clip came through")
  # an app compiled again with room for more procs (Rio's tables sharing their room): its files read again,
  # each taking the reader it had (tests/retryfiles: nine parts and five of the library's, as files)
  add_test(NAME retryfiles_setup COMMAND ${CMAKE_COMMAND} -E copy_directory ${CMAKE_CURRENT_LIST_DIR}/library ${CMAKE_CURRENT_BINARY_DIR}/retryfiles-data/lib)
  add_test(NAME retryfiles COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/retryfiles -data ${CMAKE_CURRENT_BINARY_DIR}/retryfiles-data -frames 1)
  set_tests_properties(retryfiles PROPERTIES DEPENDS retryfiles_setup PASS_REGULAR_EXPRESSION "retried, every file read again")
  # notice (library/notice.rio): a few words shown for their seconds, in their box, then gone
  # ground (library/ground.rio): its rows and see agree, a point seen where its row's ground is
  add_test(NAME ground COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/ground.rio -frames 1)
  set_tests_properties(ground PROPERTIES PASS_REGULAR_EXPRESSION "ground came through" FAIL_REGULAR_EXPRESSION "FAIL")
  add_test(NAME notice COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/notice.rio -frames 12)
  set_tests_properties(notice PROPERTIES PASS_REGULAR_EXPRESSION "notice came through")
  add_test(NAME synth COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/synth.rio -frames 1)
  set_tests_properties(synth PROPERTIES PASS_REGULAR_EXPRESSION "synth tests passed")
  # pc.btnp: a press at once, then again after 15 frames and each 4th; pc.dpadp: one way at a time
  add_test(NAME btnp COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/btnp.rio -frames 30 -hold "a 2-26, right 3-4, down 3-6")
  set_tests_properties(btnp PROPERTIES PASS_REGULAR_EXPRESSION "btnp: 2 17 21 25  steps: .1, 0.")
  # pc.pressTime: a press's app time as it came, between frames (-hold stamps them so); one the frame finds (a stick's), the frame's; who pressed first
  add_test(NAME press_time COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/presstime.rio -frames 24 -hold "a 5-8, b 9-9, x 12-13, p1y 12-12, a 15-16, lsleft 17-18")
  set_tests_properties(press_time PROPERTIES PASS_REGULAR_EXPRESSION "presstime: 8 right")
  # pc.print's layout (pc.Text: wrapped to a width, line spacing) and pc.textSize
  add_test(NAME text COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/text.rio -frames 1)
  set_tests_properties(text PROPERTIES PASS_REGULAR_EXPRESSION "text: all ok")
  # fonts from sheets: read (pc.fontRead), measured, wrapped and drawn, proportional, fixed, colored
  add_test(NAME fonts COMMAND rinc -data ${CMAKE_CURRENT_BINARY_DIR}/fonts-work ${CMAKE_CURRENT_LIST_DIR}/tests/fonts.rio -frames 1)
  set_tests_properties(fonts PROPERTIES PASS_REGULAR_EXPRESSION "fonts: all ok")
  add_test(NAME hold COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/hold.rio -frames 7 -hold "b 2-3, x 4-4, space 1-2, keyq 3-3, delete 4-4, left 5-5")
  set_tests_properties(hold PROPERTIES PASS_REGULAR_EXPRESSION "frame 0 b 0 x 0 keys 0 0 0 0 0[^f]*frame 1 b 0 x 0 keys 1 0 0 0 0[^f]*frame 2 b 1 x 0 keys 1 0 0 0 0[^f]*frame 3 b 1 x 0 keys 0 1 0 0 0[^f]*frame 4 b 0 x 1 keys 0 0 1 0 0[^f]*frame 5 b 0 x 0 keys 0 0 0 1 0[^f]*frame 6 b 0 x 0 keys 0 0 0 0 0")
  add_test(NAME app_help COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/system/help/help.rio -frames 30 -type "\\t\\n")
  # an app's own help, in its folder (apps/demo/help/intro.md): demo/intro
  set(apphelp ${CMAKE_CURRENT_BINARY_DIR}/apphelp-data)
  add_test(NAME app_help_setup COMMAND ${CMAKE_COMMAND} -E copy_directory ${CMAKE_CURRENT_LIST_DIR}/tests/apphelp ${apphelp}/apps)
  add_test(NAME app_help_own COMMAND rinc -data ${apphelp} -app demo -frames 1)
  set_tests_properties(app_help_own PROPERTIES DEPENDS app_help_setup PASS_REGULAR_EXPRESSION "found # Intro")
  # an error in a file an app included names that file, not the app's own
  set(parterror ${CMAKE_CURRENT_BINARY_DIR}/parterror-data)
  add_test(NAME part_error_setup COMMAND ${CMAKE_COMMAND} -E copy_directory ${CMAKE_CURRENT_LIST_DIR}/tests/parterror ${parterror}/apps)
  add_test(NAME part_error_compile COMMAND rinc -data ${parterror} -app broken -frames 1)
  add_test(NAME part_error_runtime COMMAND rinc -data ${parterror} -app faulty -frames 1)
  set_tests_properties(part_error_compile PROPERTIES DEPENDS part_error_setup PASS_REGULAR_EXPRESSION "broken/parts/a.rio:2:8: expected expression")
  set_tests_properties(part_error_runtime PROPERTIES DEPENDS part_error_setup PASS_REGULAR_EXPRESSION "faulty/parts/a.rio:3: runtime error: index 6 out of bounds \\(length 2\\)")
  # which app home is: the home setting's (homer, which goes home on its third frame, so starts again),
  # and rinc app/ for the session, a folder's app run from its files
  set(homedata ${CMAKE_CURRENT_BINARY_DIR}/home-data)
  add_test(NAME home_setup COMMAND ${CMAKE_COMMAND} -E copy_directory ${CMAKE_CURRENT_LIST_DIR}/tests/home ${homedata})
  add_test(NAME home_setting COMMAND rinc -data ${homedata} -frames 10)
  add_test(NAME home_session COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/home/apps/homer -data ${CMAKE_CURRENT_BINARY_DIR}/home-session-data -frames 10)
  set_tests_properties(home_setting PROPERTIES DEPENDS home_setup PASS_REGULAR_EXPRESSION "homer started[\r\n]+homer started")
  set_tests_properties(home_session PROPERTIES PASS_REGULAR_EXPRESSION "homer started[\r\n]+homer started")
  # the theme setting's theme, read by pc.theme (roles it leaves out: Rinc's own); and Themes making one
  set(themedata ${CMAKE_CURRENT_BINARY_DIR}/theme-data)
  add_test(NAME theme_setup COMMAND ${CMAKE_COMMAND} -E copy_directory ${CMAKE_CURRENT_LIST_DIR}/tests/theme ${themedata})
  add_test(NAME theme_read COMMAND rinc -data ${themedata} -app show -frames 1)
  set_tests_properties(theme_read PROPERTIES DEPENDS theme_setup PASS_REGULAR_EXPRESSION "theme 3 200 255")
  add_test(NAME themes_setup COMMAND ${CMAKE_COMMAND} -E copy_directory ${CMAKE_CURRENT_LIST_DIR}/system/rinc/themes ${themedata}/apps/rinc/themes)
  add_test(NAME app_themes_clean COMMAND ${CMAKE_COMMAND} -E rm -rf ${themedata}/save/rinc/themes/fresh.theme.rio ${themedata}/stash) # (made fresh each run, not an earlier run's; and Themes from its list, not where it was left)
  add_test(NAME app_themes COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/system/themes/themes.rio -data ${themedata} -frames 30 -type "\\f\\fn\\wfresh\\n")
  add_test(NAME app_themes_made COMMAND ${CMAKE_COMMAND} -E cat ${themedata}/save/rinc/themes/fresh.theme.rio)
  set_tests_properties(themes_setup PROPERTIES DEPENDS theme_setup)
  set_tests_properties(app_themes_clean PROPERTIES DEPENDS themes_setup)
  set_tests_properties(app_themes PROPERTIES DEPENDS app_themes_clean)
  set_tests_properties(app_themes_made PROPERTIES DEPENDS app_themes PASS_REGULAR_EXPRESSION "# fresh: from")
  # editing a locked theme (show/odd, the one in use) makes its copy, show/odd+, in show's save space
  set(themecopy ${CMAKE_CURRENT_BINARY_DIR}/theme-copy-data)
  add_test(NAME theme_copy_setup COMMAND ${CMAKE_COMMAND} -E copy_directory ${CMAKE_CURRENT_LIST_DIR}/tests/theme ${themecopy})
  add_test(NAME theme_copy_clean COMMAND ${CMAKE_COMMAND} -E rm -rf ${themecopy}/save/show/themes/odd.theme.rio ${themecopy}/stash) # (made each run, from the list)
  add_test(NAME app_themes_copy COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/system/themes/themes.rio -data ${themecopy} -frames 30 -type "\\f\\fe")
  add_test(NAME app_themes_copied COMMAND ${CMAKE_COMMAND} -E cat ${themecopy}/save/show/themes/odd.theme.rio)
  set_tests_properties(theme_copy_clean PROPERTIES DEPENDS theme_copy_setup)
  set_tests_properties(app_themes_copy PROPERTIES DEPENDS theme_copy_clean)
  set_tests_properties(app_themes_copied PROPERTIES DEPENDS app_themes_copy PASS_REGULAR_EXPRESSION "# Odd: two roles")
  # an app's stash: none the first time, then what it wrote
  set(stash ${CMAKE_CURRENT_BINARY_DIR}/stash-data)
  add_test(NAME stash_clear COMMAND ${CMAKE_COMMAND} -E rm -rf ${stash})
  add_test(NAME stash_first COMMAND rinc -data ${stash} ${CMAKE_CURRENT_LIST_DIR}/tests/stash.rio -frames 1)
  add_test(NAME stash_again COMMAND rinc -data ${stash} ${CMAKE_CURRENT_LIST_DIR}/tests/stash.rio -frames 1)
  set_tests_properties(stash_first PROPERTIES DEPENDS stash_clear PASS_REGULAR_EXPRESSION "^none[\r\n]+0 0 0 -1[\r\n]+-1 true")
  set_tests_properties(stash_again PROPERTIES DEPENDS stash_first PASS_REGULAR_EXPRESSION "^here[\r\n]+0 0 0 -1[\r\n]+-1 true")
  # an app's memory: the -m report
  add_test(NAME memory_report COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/apps/chord -m)
  set_tests_properties(memory_report PROPERTIES PASS_REGULAR_EXPRESSION "fits in the 256 KB app space")
  set(game ${CMAKE_CURRENT_BINARY_DIR}/breakout-game${CMAKE_EXECUTABLE_SUFFIX})
  add_test(NAME export_native COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/apps/breakout.rio -export ${game})
  add_test(NAME export_native_runs COMMAND ${game} -frames 180 -o ${CMAKE_CURRENT_BINARY_DIR}/breakout-game.ppm)
  set_tests_properties(export_native_runs PROPERTIES DEPENDS export_native)
  # (the exported game draws exactly what rinc does running the app)
  add_test(NAME export_native_same COMMAND ${CMAKE_COMMAND} -E compare_files ${CMAKE_CURRENT_BINARY_DIR}/breakout.ppm ${CMAKE_CURRENT_BINARY_DIR}/breakout-game.ppm)
  set_tests_properties(export_native_same PROPERTIES DEPENDS "export_native_runs;app_breakout")
  # every rio example in the docs, run by a headless rinc (with Rio's runner, once lib/rio has it)
  find_package(Python3 COMPONENTS Interpreter)
  if(Python3_FOUND) # (an export: the program and its game, not rinc's tools: the web players, the board's firmware)
    set(withTools "")
    if(RINC_WEB_WASM OR RINC_BOARD_UF2)
      set(withTools tools)
    endif()
    add_test(NAME turbo COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/turbo.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/turbo-work) # (the setting, and exports with it)
    set_tests_properties(turbo PROPERTIES PASS_REGULAR_EXPRESSION "turbo came through")
    add_test(NAME export_lean COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/exportlean.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/export-lean ${withTools})
    set_tests_properties(export_lean PROPERTIES PASS_REGULAR_EXPRESSION "exports came through lean")
  endif()
  if(Python3_FOUND AND EXISTS ${RIO_DIR}/tests/docs.py)
    add_test(NAME docs COMMAND Python3::Interpreter ${RIO_DIR}/tests/docs.py $<TARGET_FILE:rinc>
      ${CMAKE_CURRENT_LIST_DIR}/docs ${CMAKE_CURRENT_LIST_DIR}/README.md -- -frames 2 -data ${CMAKE_CURRENT_BINARY_DIR}/docs-data)
    set_tests_properties(docs PROPERTIES PASS_REGULAR_EXPRESSION "all [0-9]+ doc examples passed")
  endif()
  if(Python3_FOUND) # apps' compiled images, cached
    add_test(NAME synth_played COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/synth.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/synth-out)
    set_tests_properties(synth_played PROPERTIES PASS_REGULAR_EXPRESSION "the synth came through")
    # a library in a folder, from the card: its entry file found, its parts included (as Rinc's ui is built)
    add_test(NAME folder_lib COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/folderlib.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/folder-lib-data)
    add_test(NAME ui_props COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/uiprops.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/ui-props-data --runs 12)
    set_tests_properties(ui_props PROPERTIES PASS_REGULAR_EXPRESSION "the ui kept its properties")
    add_test(NAME term_keys COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/termkeys.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/term-keys-data)
    set_tests_properties(term_keys PROPERTIES PASS_REGULAR_EXPRESSION "a terminal.s keys came through")
    # the web page's controllers: each face button as its letter says (a Nintendo pad's A on the right), as the board's and the desktop's
    add_test(NAME pad_labels COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/padlabels.py)
    set_tests_properties(pad_labels PROPERTIES SKIP_RETURN_CODE 77 PASS_REGULAR_EXPRESSION "each pad.s face buttons as their letters say")
    # an app compiled on the desktop and on a 32-bit machine (the board's kind; wasm32, in node): how near its
    # limits it came, the same line for line (tests/fitsame.c built both ways, with Rio's settings here)
    add_executable(fitsame tests/fitsame.c)
    target_link_libraries(fitsame PRIVATE riocore)
    add_test(NAME fit_same COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/fitsame.py $<TARGET_FILE:fitsame> ${RIO_DIR}
      ${CMAKE_CURRENT_BINARY_DIR}/fit-same-work -Drio_SMALL -Drio_MAX_FFI=${RINC_MAX_FFI} -Drio_COMPILER_ROOM=${RINC_COMPILER_ROOM})
    set_tests_properties(fit_same PROPERTIES SKIP_RETURN_CODE 77 PASS_REGULAR_EXPRESSION "fit the same: the desktop and a 32-bit machine")
    # an app measured (rinc -m) from the host, from the data folder, and with the data folder's copy of the library:
    # the same line for line, its native procs' machine code counted, as the board makes it
    add_test(NAME fit_paths COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/fitpaths.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/fit-paths-work)
    set_tests_properties(fit_paths PROPERTIES PASS_REGULAR_EXPRESSION "fit paths: the same from the host")
    if(RINC_BOARD_UF2) # rinc -setup-board without a board: the card's files into a reader's card, the firmware onto a bootloader's drive
      add_test(NAME setup_board COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/boardsetup.py $<TARGET_FILE:rinc> ${uf2} ${RIO_DIR}
        ${CMAKE_CURRENT_BINARY_DIR}/setup-board-work)
      set_tests_properties(setup_board PROPERTIES PASS_REGULAR_EXPRESSION "setting up a board came through")
      if(RINC_WEB_WASM AND RINC_WEB_WASM_FULL) # a release's downloads (tools/package.py), this one unpacked and run: its tools from runners/, -export -for
        add_test(NAME package COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/package.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/package-work)
        set_tests_properties(package PROPERTIES PASS_REGULAR_EXPRESSION "packaging came through")
      endif()
    endif()
    add_test(NAME hold_frame COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/holdframe.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/hold-frame-data)
    set_tests_properties(hold_frame PROPERTIES PASS_REGULAR_EXPRESSION "held frames came through")
    add_test(NAME ui_fonts COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/uifonts.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/ui-fonts-data)
    set_tests_properties(ui_fonts PROPERTIES PASS_REGULAR_EXPRESSION "the ui came through in its fonts")
    # Help's pages: pictures, Rio's code colored, links picked by typing, a tutorial's taller lines, the contents' sets
    add_test(NAME help_pages COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/helppages.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_LIST_DIR}/system ${CMAKE_CURRENT_BINARY_DIR}/help-pages-data)
    set_tests_properties(help_pages PROPERTIES PASS_REGULAR_EXPRESSION "the help pages came through")
    # home's welcome, once a machine (the keys, and where it is again: Help's first link, Start here)
    add_test(NAME welcome COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/welcome.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_LIST_DIR}/system ${CMAKE_CURRENT_BINARY_DIR}/welcome-data)
    set_tests_properties(welcome PROPERTIES PASS_REGULAR_EXPRESSION "the welcome came through")
    # the overlay's words for newcomers: the system key's strip (keys as keys' caps), and the buttons' keys said once
    add_test(NAME sys_strip COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/sysstrip.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_LIST_DIR} ${CMAKE_CURRENT_BINARY_DIR}/sys-strip-data)
    set_tests_properties(sys_strip PROPERTIES PASS_REGULAR_EXPRESSION "the strip came through")
    # a press that starts an app isn't its till let go 4 frames: a worn button's bounce isn't a press
    add_test(NAME bounce COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/bounce.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/bounce-data)
    set_tests_properties(bounce PROPERTIES PASS_REGULAR_EXPRESSION "the bounce came through")
    # Sys+R: this app again, its stash kept; Sys+Shift+R: from scratch, its stash dropped
    add_test(NAME sys_r COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/sysr.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/sys-r-data)
    set_tests_properties(sys_r PROPERTIES PASS_REGULAR_EXPRESSION "Sys\\+R came through")
    # the focus frames (an area's, a view's, a list's marked pick) drawn as the frame ends, over what came after
    add_test(NAME ui_focus COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/uifocus.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/ui-focus-data)
    set_tests_properties(ui_focus PROPERTIES PASS_REGULAR_EXPRESSION "the focus frames came through")
    add_test(NAME ui_flex COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/uiflex.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/ui-flex-data)
    set_tests_properties(ui_flex PROPERTIES PASS_REGULAR_EXPRESSION "flex came through")
    add_test(NAME ui_fuzz COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tools/uifuzz.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/ui-fuzz-data --runs 18 --frames 100)
    set_tests_properties(ui_fuzz PROPERTIES PASS_REGULAR_EXPRESSION "18 runs, 0 with problems")
    set_tests_properties(folder_lib PROPERTIES PASS_REGULAR_EXPRESSION "a folder library came through")
    # the ui library: a form driven by the keyboard, Alt letters, a controller and clicks
    add_test(NAME ui COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/ui.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/ui-out)
    set_tests_properties(ui PROPERTIES PASS_REGULAR_EXPRESSION "the ui came through")
    # players: each one's buttons; Back, any player's, the command list, any player working it, the app and its sound held under it
    add_test(NAME players COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/players.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/players-out)
    set_tests_properties(players PROPERTIES PASS_REGULAR_EXPRESSION "players: each their own; Back the command list")
    # a voice's rate, volume and pan (pc.soundSet), as mixed
    add_test(NAME sound_set COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/soundset.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/soundset-out)
    set_tests_properties(sound_set PROPERTIES PASS_REGULAR_EXPRESSION "soundSet: rate, volume and pan heard")
    add_test(NAME app_cache COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/cache.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/cache-data)
    set_tests_properties(app_cache PROPERTIES PASS_REGULAR_EXPRESSION "the cache came through")
    add_test(NAME projects COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/projects.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/projects-data)
    set_tests_properties(projects PROPERTIES PASS_REGULAR_EXPRESSION "projects came through")
    add_test(NAME logs COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/logs.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_LIST_DIR}/system ${CMAKE_CURRENT_BINARY_DIR}/logs-data)
    set_tests_properties(logs PROPERTIES PASS_REGULAR_EXPRESSION "logs came through")
    # Rinc's own font, drawn from its sheet where it lies (src/core/rinc-font.png's bytes, font.c)
    add_test(NAME fontsheet COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/fontsheet.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/fontsheet-work)
    set_tests_properties(fontsheet PROPERTIES PASS_REGULAR_EXPRESSION "fontsheet came through")
    # pictures at 1, 2, 4 and 8 bits, read at their own depth and as bytes, drawn alike, mapped (plans/sheets.md)
    add_test(NAME depths COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/depths.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/depths-work)
    set_tests_properties(depths PROPERTIES PASS_REGULAR_EXPRESSION "depths came through" FAIL_REGULAR_EXPRESSION "FAIL")
    add_test(NAME commands COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/commands.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_LIST_DIR}/tests ${CMAKE_CURRENT_BINARY_DIR}/commands-data)
    set_tests_properties(commands PROPERTIES PASS_REGULAR_EXPRESSION "commands came through")
    add_test(NAME home_keys COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/home.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_LIST_DIR}/system/home ${CMAKE_CURRENT_BINARY_DIR}/home-keys-data)
    set_tests_properties(home_keys PROPERTIES PASS_REGULAR_EXPRESSION "home came through")
    add_test(NAME opening COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/opening.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_LIST_DIR}/system ${CMAKE_CURRENT_BINARY_DIR}/opening-data)
    add_test(NAME leaving COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/leaving.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_LIST_DIR}/system ${CMAKE_CURRENT_BINARY_DIR}/leaving-data)
    add_test(NAME transform COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/transform.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/transform-test)
    add_test(NAME start_keys COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/startkeys.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/startkeys-test)
    add_test(NAME shapes COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/shapes.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/shapes-test)
    add_test(NAME recent_apps COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/recentapps.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/recent-apps)
    add_test(NAME file_parts COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/fileparts.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/file-parts-data)
    add_test(NAME folder_files COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/folderfiles.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/folder-files-work)
    add_test(NAME print_screen COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/shot.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/print-screen-work)
    add_test(NAME color_list COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/colorlist.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/color-list-work)
    set_tests_properties(color_list PROPERTIES PASS_REGULAR_EXPRESSION "colour lists came through")
    add_test(NAME typed_buttons COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/typedbuttons.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/typed-buttons-work)
    add_test(NAME frame_time COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/frametime.rio -frames 130)
    # board speed (plans/board-speed.md): -board's frames as the board would run them: a frame over 1/60 s
    # on the board takes more, the ones after skipped; a loop the board's JIT compiles costs what it would there
    add_test(NAME board_text COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/boardtext.rio -board -frames 60)
    set_tests_properties(board_text PROPERTIES PASS_REGULAR_EXPRESSION "board text: draws by 0.9 s: (18|19|20)[^0-9]")
    add_test(NAME docs_book COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/docsbook.py ${CMAKE_CURRENT_BINARY_DIR}/docsbook ${RIO_DIR}) # (the docs as the site's book: every app's help page in it, Rio's code colored)
    set_tests_properties(docs_book PROPERTIES PASS_REGULAR_EXPRESSION "the docs book came through")
    add_test(NAME board_paths COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/boardpaths.rio -board -frames 1) # (each drawing path its own cost: a radial gradient, shade, an ellipse's rows, a transformed blit off the interpolator)
    set_tests_properties(board_paths PROPERTIES PASS_REGULAR_EXPRESSION "board paths: radial [1-9][0-9][0-9] shaded [2-9][0-9] ellipse [1-4][0-9] turned 48 wide [2-6][0-9][^0-9]")
    add_test(NAME meter_native COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/meternative.py $<TARGET_FILE:rinc> ${RIO_DIR} ${CMAKE_CURRENT_BINARY_DIR}/meter-native-work) # (native code counted as the board runs it: native calls, native drawing)
    set_tests_properties(meter_native PROPERTIES PASS_REGULAR_EXPRESSION "native code counted native")
    add_test(NAME board_paths_2 COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/boardpaths.rio -board -frames 1) # (the next fit's: badges, a proportional font, a colour map, clipped text, a half screen's cls, a narrow rect)
    set_tests_properties(board_paths_2 PROPERTIES PASS_REGULAR_EXPRESSION "board paths 2: badges 1[5-9] proportional [5-7] mapped [4-5][0-9] clipped text [3-5] half cls 1[2-7] narrow rect [6-8][^0-9]")
    add_test(NAME board_slack_exact COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/boardslack.rio -board -frames 60)
    set_tests_properties(board_slack_exact PROPERTIES PASS_REGULAR_EXPRESSION "board slack: draws by 0.9 s: (27|28)[^0-9]")
    add_test(NAME board_slack_play COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/boardslack.rio -board -play -frames 60)
    set_tests_properties(board_slack_play PROPERTIES PASS_REGULAR_EXPRESSION "board slack: draws by 0.9 s: (54|55)[^0-9]")
    add_test(NAME app_time COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/apptime.rio -frames 50)
    set_tests_properties(app_time PROPERTIES PASS_REGULAR_EXPRESSION "at the first frame: true[^!]*after its reset: true" FAIL_REGULAR_EXPRESSION "false")
    add_test(NAME board_loop_jit COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/boardloop.rio -board -frames 60)
    set_tests_properties(board_loop_jit PROPERTIES PASS_REGULAR_EXPRESSION "board loop: updates by 0.9 s: (54|55)[^0-9]")
    add_test(NAME board_loop_nojit COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/boardloop.rio -board -nojit -frames 60)
    set_tests_properties(board_loop_nojit PROPERTIES PASS_REGULAR_EXPRESSION "board loop: updates by 0.9 s: (18|19|20)[^0-9]")
    # a sprite sheet's flags in its PNG: written, and read back as records, by sprite and by name
    # pc.clip: each kind of drawing kept inside a box, the clip before given back, cls not clipped
    # pc.target and pc.shade: drawing into an image; a colour table through every kind of drawing and depth
    add_test(NAME draw_target COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/drawtarget.rio -frames 3)
    set_tests_properties(draw_target PROPERTIES FAIL_REGULAR_EXPRESSION "FAIL" PASS_REGULAR_EXPRESSION "all ok[^!]*each frame ok")
    # pc.blitRows: each row its own u, v and steps, every pixel as worked out (wrapped or not, clipped)
    add_test(NAME blit_rows COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/blitrows.rio -frames 1)
    set_tests_properties(blit_rows PROPERTIES FAIL_REGULAR_EXPRESSION "FAIL" PASS_REGULAR_EXPRESSION "blitRows: all ok")
    # pc.gradient: linear and radial, dithered and banded; shapes, lines, pset, text; through a colour table
    add_test(NAME gradient COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/gradient.rio -frames 3)
    set_tests_properties(gradient PROPERTIES FAIL_REGULAR_EXPRESSION "FAIL" PASS_REGULAR_EXPRESSION "all ok[^!]*each frame ok")
    # pc.keyBase, pc.shifted: a letter either case one key (Caps Lock or not), Shift's own told apart
    add_test(NAME key_case COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/keys.rio -frames 1)
    set_tests_properties(key_case PROPERTIES FAIL_REGULAR_EXPRESSION "FAIL" PASS_REGULAR_EXPRESSION "keys: all ok")
    add_test(NAME draw_clip COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/drawclip.rio -frames 3)
    set_tests_properties(draw_clip PROPERTIES FAIL_REGULAR_EXPRESSION "FAIL" PASS_REGULAR_EXPRESSION "clip: all ok[^!]*clip: each frame ok")
    add_test(NAME sys_pc COMMAND rinc -data ${CMAKE_CURRENT_BINARY_DIR}/sys-pc-work ${CMAKE_CURRENT_LIST_DIR}/tests/syspc.rio -frames 1)
    set_tests_properties(sys_pc PROPERTIES FAIL_REGULAR_EXPRESSION "FAIL" PASS_REGULAR_EXPRESSION "sys pc: all ok")
    add_test(NAME sticks COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/sticks.rio -frames 6 -hold "lsright 0-9, rsup 0-9") # (pc.sticks: both sticks and the triggers at once)
    set_tests_properties(sticks PROPERTIES PASS_REGULAR_EXPRESSION "sticks: true true true")
    add_test(NAME image_flags COMMAND rinc -data ${CMAKE_CURRENT_BINARY_DIR}/image-flags-work ${CMAKE_CURRENT_LIST_DIR}/tests/imageflags.rio -frames 1)
    set_tests_properties(image_flags PROPERTIES PASS_REGULAR_EXPRESSION "image flags: all ok")
    # a file read again starts from its start, however far the last read went (the board keeps files read)
    add_test(NAME reopen COMMAND rinc -data ${CMAKE_CURRENT_BINARY_DIR}/reopen-work ${CMAKE_CURRENT_LIST_DIR}/tests/reopen.rio -frames 1)
    set_tests_properties(reopen PROPERTIES PASS_REGULAR_EXPRESSION "reopen: all ok")
    # the command list: Print Screen while it's up; an app started then starts without it
    add_test(NAME version COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/version.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/version-work) # (where a build came from)
    set_tests_properties(version PROPERTIES PASS_REGULAR_EXPRESSION "the version came through")
    add_test(NAME pointer_free COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/pointerfree.py) # (the mouse never held in: desktop, web)
    set_tests_properties(pointer_free PROPERTIES PASS_REGULAR_EXPRESSION "the pointer goes free")
    add_test(NAME command_list COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/cmdlist.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/command-list-work)
    set_tests_properties(command_list PROPERTIES PASS_REGULAR_EXPRESSION "the command list came through")
    add_test(NAME stale_lib COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/stalelib.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/stale-lib-work)
    add_test(NAME app_list COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/applist.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/app-list-work)
    set_tests_properties(app_list PROPERTIES PASS_REGULAR_EXPRESSION "the app list came through")
    add_test(NAME areas COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/areas.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/areas-work)
    set_tests_properties(areas PROPERTIES PASS_REGULAR_EXPRESSION "own areas came through")
    add_test(NAME check_lib COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/checklib.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/check-lib-work)
    set_tests_properties(check_lib PROPERTIES PASS_REGULAR_EXPRESSION "fits, completes and marks errors")
    add_test(NAME help_place COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/helpplace.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/help-place-work)
    add_test(NAME sys_help COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/syshelp.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/sys-help-work)
    add_test(NAME many_helps COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/manyhelps.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/many-helps-work)
    add_test(NAME songs_library COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/song.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/song-library-work)
    # a song's tracks: read and written (rinc music 3), played side by side, their voices shifting; pc.freeVoice
    add_test(NAME song_tracks COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/songtracks.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/song-tracks-work)
    set_tests_properties(song_tracks PROPERTIES PASS_REGULAR_EXPRESSION "song tracks came through")
    # a song's rhythm: a pattern's meter, a placement's start past its step (read, written, played), placements
    # put in order of their starts, a placement's time and the song's now, in ticks
    add_test(NAME song_rhythm COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/songrhythm.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/song-rhythm-work)
    set_tests_properties(song_rhythm PROPERTIES PASS_REGULAR_EXPRESSION "song rhythm came through")
    # a sound smoothed (Sound's file: two digits after its notes): read, and played so alone and in a song (noise glides)
    add_test(NAME sound_smooth COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/soundsmooth.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/sound-smooth-work)
    set_tests_properties(sound_smooth PROPERTIES PASS_REGULAR_EXPRESSION "smoothed sounds read and played so")
    add_test(NAME declick COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/declick.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/declick-work)
    set_tests_properties(declick PROPERTIES PASS_REGULAR_EXPRESSION "no click")
    # Sound's files converted once to the pitches from 2026-12 (tools/pitches.py: every pitch 12 up), heard as before
    add_test(NAME sound_pitches COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/soundpitches.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/sound-pitches-work)
    set_tests_properties(sound_pitches PROPERTIES PASS_REGULAR_EXPRESSION "sound files converted to the new pitches, heard as before")
    add_test(NAME bundle_image COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/bundleimage.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/bundle-image-work)
    set_tests_properties(frame_time PROPERTIES PASS_REGULAR_EXPRESSION "time at frame 120: 120 frames in")
    set_tests_properties(file_parts PROPERTIES PASS_REGULAR_EXPRESSION "file parts came through")
    add_test(NAME maps COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/maps.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_LIST_DIR}/library ${CMAKE_CURRENT_BINARY_DIR}/maps-data)
    set_tests_properties(maps PROPERTIES PASS_REGULAR_EXPRESSION "maps came through")
    # undolog: undo and redo kept on the card
    add_test(NAME undolog COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/undolog.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_LIST_DIR}/library ${CMAKE_CURRENT_BINARY_DIR}/undolog-data)
    set_tests_properties(undolog PROPERTIES PASS_REGULAR_EXPRESSION "undolog came through")
    # the library built in: imported with nothing on the card; a card's own file first
    add_test(NAME library_builtin COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/libwins.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/libwins-data)
    set_tests_properties(library_builtin PROPERTIES PASS_REGULAR_EXPRESSION "the library built in, and the card.s own first")
    set_tests_properties(opening PROPERTIES PASS_REGULAR_EXPRESSION "opening came through")
    add_test(NAME image_room COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/imageroom.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/imageroom-data)
    set_tests_properties(image_room PROPERTIES PASS_REGULAR_EXPRESSION "image room came through")
    add_test(NAME files COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/files.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_LIST_DIR}/system/files/files.rio ${CMAKE_CURRENT_BINARY_DIR}/files-data)
    set_tests_properties(files PROPERTIES PASS_REGULAR_EXPRESSION "files came through")
    add_test(NAME dev_folder COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/devfolder.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/devfolder-work)
    set_tests_properties(dev_folder PROPERTIES PASS_REGULAR_EXPRESSION "the dev folder came through")
    add_test(NAME multifile COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/multifile.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/multifile-data)
    set_tests_properties(multifile PROPERTIES PASS_REGULAR_EXPRESSION "more files came through")
    add_test(NAME editor COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/editor.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_LIST_DIR}/system ${CMAKE_CURRENT_BINARY_DIR}/editor-data)
    set_tests_properties(editor PROPERTIES PASS_REGULAR_EXPRESSION "the editor came through")
    # Edit's check gives way to input: stopped as a key comes (pc.checkRio's 1), checked again at a pause
    add_test(NAME check_stop COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/checkstop.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_LIST_DIR}/system ${CMAKE_CURRENT_BINARY_DIR}/check-stop-work)
    set_tests_properties(check_stop PROPERTIES PASS_REGULAR_EXPRESSION "Edit's check gives way to input")
    # installing apps from a bundle (a zip, as a release's) and from an app's folder
    add_test(NAME install_bundle COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/bundle.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/bundle-data)
    set_tests_properties(install_bundle PROPERTIES PASS_REGULAR_EXPRESSION "bundles came through")
    add_test(NAME colors_moves COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/colors.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_LIST_DIR}/system/colors ${CMAKE_CURRENT_BINARY_DIR}/colors-moves-data)
    set_tests_properties(colors_moves PROPERTIES PASS_REGULAR_EXPRESSION "colors came through")
  endif()
  # pc.rio, the host procs written out, is what pc_host.h has, and matches what rinc registers
  add_executable(rinc_pc_test tests/pc.c ${RIO_DIR}/src/header.c)
  target_link_libraries(rinc_pc_test PRIVATE rinccore)
  target_compile_definitions(rinc_pc_test PRIVATE rinc_MAX_FFI=${RINC_MAX_FFI})
  add_test(NAME pc_declared COMMAND rinc_pc_test ${CMAKE_CURRENT_LIST_DIR}/src/core/pc.rio ${CMAKE_CURRENT_LIST_DIR}/src/core/pc_host.h)
  set_tests_properties(pc_declared PROPERTIES PASS_REGULAR_EXPRESSION "pc.rio declares all [0-9]+ host procs")
  # core_host.h has Rio's core.rio as it is now (for pc.moduleSource): made again, the same
  add_test(NAME core_header_make COMMAND rinc -H ${CMAKE_CURRENT_BINARY_DIR}/core_host_now.h ${RIO_DIR}/src/core.rio)
  add_test(NAME core_header COMMAND ${CMAKE_COMMAND} -E compare_files ${CMAKE_CURRENT_BINARY_DIR}/core_host_now.h ${CMAKE_CURRENT_LIST_DIR}/src/core/core_host.h)
  set_tests_properties(core_header PROPERTIES DEPENDS core_header_make)
  # desktop.rio (the desktop's own module: board setup) is what desktop_host.h has
  add_test(NAME desktop_header_make COMMAND rinc -H ${CMAKE_CURRENT_BINARY_DIR}/desktop_host_now.h ${CMAKE_CURRENT_LIST_DIR}/src/desktop/desktop.rio)
  add_test(NAME desktop_header COMMAND ${CMAKE_COMMAND} -E compare_files ${CMAKE_CURRENT_BINARY_DIR}/desktop_host_now.h ${CMAKE_CURRENT_LIST_DIR}/src/desktop/desktop_host.h)
  set_tests_properties(desktop_header PROPERTIES DEPENDS desktop_header_make)
  # typed keys, as a terminal sends them, with their modifiers
  add_executable(rinc_keys_test tests/keys.c)
  target_link_libraries(rinc_keys_test PRIVATE rinccore)
  add_test(NAME keys COMMAND rinc_keys_test)
  # the system volume, kept in the settings: read as Rinc starts, written a second after it last changed
  add_executable(rinc_volume_test tests/volume.c)
  target_link_libraries(rinc_volume_test PRIVATE rinccore)
  add_test(NAME volume COMMAND rinc_volume_test)
  # frame times on a clock that's been running long (the performance strip's)
  # the board's lines over serial, taken only once whole (Setup failed a good file on half a line)
  add_executable(rinc_boardlines_test tests/boardlines.c)
  target_include_directories(rinc_boardlines_test PRIVATE src/desktop)
  add_test(NAME board_lines COMMAND rinc_boardlines_test)
  set_tests_properties(board_lines PROPERTIES PASS_REGULAR_EXPRESSION "board lines: all whole")
  add_executable(rinc_clock_test tests/clock.c)
  target_link_libraries(rinc_clock_test PRIVATE rinccore)
  add_test(NAME clock COMMAND rinc_clock_test)
  # Caps Lock on the board: letters capitals, Shift small again, other keys left (keyboard.c's rule)
  add_executable(rinc_capslock_test tests/capslock.c)
  target_link_libraries(rinc_capslock_test PRIVATE rinccore)
  add_test(NAME caps_lock COMMAND rinc_capslock_test)
  # the desktop's mouse over the margins past Rinc's screen: the system's pointer there, never held at the edge
  add_executable(rinc_mouseover_test tests/mouseover.c)
  target_link_libraries(rinc_mouseover_test PRIVATE rinccore)
  add_test(NAME mouse_over COMMAND rinc_mouseover_test)
  set_tests_properties(mouse_over PROPERTIES PASS_REGULAR_EXPRESSION "the mouse goes past the screen")
  # a USB mouse on the board: its buttons, X, Y and wheel, where its report descriptor puts them
  add_executable(rinc_mouselayout_test tests/mouselayout.c)
  target_link_libraries(rinc_mouselayout_test PRIVATE rinccore)
  add_test(NAME mouse_layout COMMAND rinc_mouselayout_test)
  set_tests_properties(mouse_layout PROPERTIES PASS_REGULAR_EXPRESSION "mouse layouts: all read")
  # the board's keyboard.c, its reports replayed over stand-ins for TinyUSB: Sys and Alt+Tab's keys not typed, rollovers ignored
  add_executable(rinc_boardkeys_test tests/boardkeys.c)
  target_include_directories(rinc_boardkeys_test PRIVATE tests/usbhost)
  target_link_libraries(rinc_boardkeys_test PRIVATE rinccore)
  add_test(NAME board_keys COMMAND rinc_boardkeys_test)
  set_tests_properties(board_keys PROPERTIES PASS_REGULAR_EXPRESSION "board keys: all came through")
  set_tests_properties(keys PROPERTIES PASS_REGULAR_EXPRESSION "all keys came through")
  # an exported program's own files, and -files', read as storage's are (pc.dir, pc.fileRead)
  set(bf ${CMAKE_CURRENT_BINARY_DIR}/bf-game${CMAKE_EXECUTABLE_SUFFIX})
  add_test(NAME export_files COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/tests/bundlefiles/bf/bf.rio -files apps/extra=${CMAKE_CURRENT_LIST_DIR}/tests/bundlefiles/extra -export ${bf})
  add_test(NAME export_files_read COMMAND ${bf} -frames 1 -data ${CMAKE_CURRENT_BINARY_DIR}/bf-data)
  set_tests_properties(export_files_read PROPERTIES DEPENDS export_files
    PASS_REGULAR_EXPRESSION "data 1 f a.txt[\r\n]+a true from the app[\r\n]+extra 2 d sub f b.txt[\r\n]+c true deeper[\r\n]+none -1 -1")
  # a bundle of two apps, exported: it starts at the one -home names
  set(pair ${CMAKE_CURRENT_BINARY_DIR}/pair-game${CMAKE_EXECUTABLE_SUFFIX})
  add_test(NAME export_bundle COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/apps/bounce.rio ${CMAKE_CURRENT_LIST_DIR}/apps/hello.rio -export ${pair} -home hello)
  add_test(NAME export_bundle_runs COMMAND ${pair} -frames 2 -data ${CMAKE_CURRENT_BINARY_DIR}/pair-data)
  set_tests_properties(export_bundle_runs PROPERTIES DEPENDS export_bundle PASS_REGULAR_EXPRESSION "drawn at")
  if(Python3_FOUND) # Cloudlamp, exported as a program, and as a page (with a web player: run in node, where there's node)
    set(exportedWeb "")
    if(RINC_WEB_WASM)
      set(exportedWeb web)
    endif()
    # Cloudlamp's walls from its sheet's flags: walking left, stopped by the clouds
    # pc.screen: half and quarter screens, drawn big, clipped to their size
    add_test(NAME screen_modes COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/screenmode.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_LIST_DIR}/tests/screenmode.rio ${CMAKE_CURRENT_BINARY_DIR}/screen-modes-work)
    set_tests_properties(screen_modes PROPERTIES PASS_REGULAR_EXPRESSION "screen modes came through")
    add_test(NAME cloudlamp_walk COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/cloudlampwalk.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_LIST_DIR}/apps/cloudlamp ${CMAKE_CURRENT_BINARY_DIR}/cloudlamp-walk-work)
    set_tests_properties(cloudlamp_walk PROPERTIES PASS_REGULAR_EXPRESSION "cloudlamp walk: stopped by the clouds")
    add_test(NAME exported_cloudlamp COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/exported.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/exported-work ${exportedWeb})
    set_tests_properties(exported_cloudlamp PROPERTIES PASS_REGULAR_EXPRESSION "exported Cloudlamp( came through|: the program came through)")
  endif()
  if(RINC_WEB_WASM)
    add_test(NAME export_web COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/apps/breakout.rio -web ${CMAKE_CURRENT_BINARY_DIR}/breakout.html)
    if(RINC_WEB_WASM_FULL) # (the console runs Rio itself, so its page gets the player with the compiler)
      add_test(NAME export_web_full COMMAND rinc ${CMAKE_CURRENT_LIST_DIR}/system/home/home.rio ${CMAKE_CURRENT_LIST_DIR}/system/console/console.rio
        -web ${CMAKE_CURRENT_BINARY_DIR}/rinc.html)
      if(Python3_FOUND) # a bundle dropped on a page, run in node (skipped without it)
        add_test(NAME web_drop COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/webdrop.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/webdrop)
        set_tests_properties(web_drop PROPERTIES SKIP_RETURN_CODE 77 PASS_REGULAR_EXPRESSION "web drops came through")
        # keys pressed on a page: any character with Ctrl or Alt, as pc.key() gives it everywhere
        add_test(NAME web_keys COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/webkeys.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/webkeys)
        set_tests_properties(web_keys PROPERTIES SKIP_RETURN_CODE 77 PASS_REGULAR_EXPRESSION "web keys came through")
        add_test(NAME web_sharp COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/websharp.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/websharp)
        set_tests_properties(web_sharp PROPERTIES SKIP_RETURN_CODE 77 PASS_REGULAR_EXPRESSION "web pixels sharp came through")
        # the demo site's pages, made as the site is (tools/demosite.py), each played; the whole Rinc as a program too
        # a page's storage in IndexedDB, other tabs told of each change, what localStorage had moved in
        # the smaller player a page can have: the one with the compiler for an app that writes apps (appfiles)
        add_test(NAME web_player COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/webplayer.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/web-player)
        set_tests_properties(web_player PROPERTIES PASS_REGULAR_EXPRESSION "each page got its player")
        add_test(NAME web_storage COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/webstore.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/web-storage)
        set_tests_properties(web_storage PROPERTIES SKIP_RETURN_CODE 77 PASS_REGULAR_EXPRESSION "web storage came through")
        add_test(NAME desktop_only COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/desktoponly.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/desktop-only)
        set_tests_properties(desktop_only PROPERTIES SKIP_RETURN_CODE 77 PASS_REGULAR_EXPRESSION "desktop-only apps came through")
        # a zip as the stick (/stick, read only): listed, read, copied off; a drop on a Rinc with home is one
        add_test(NAME stick COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/stick.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/stick-work)
        set_tests_properties(stick PROPERTIES PASS_REGULAR_EXPRESSION "the stick came through")
        # pc.boot(): counted in /save/rinc/boot, the old /boot carried over once
        add_test(NAME boot COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/boot.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/boot-work)
        set_tests_properties(boot PROPERTIES PASS_REGULAR_EXPRESSION "boot came through")
        add_test(NAME demo_site COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/demosite.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/demo-site)
        set_tests_properties(demo_site PROPERTIES SKIP_RETURN_CODE 77 PASS_REGULAR_EXPRESSION "demo site came through")
        # the web site (tools/site.py: the front page, the demos, the tutorials book's source; moved from Studio
        # 2026-12-22), its pictures' pixels sharp (site/sharp.js, in node), and the tutorials' programs compiling
        add_test(NAME site COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/site.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/site-work)
        set_tests_properties(site PROPERTIES PASS_REGULAR_EXPRESSION "the site came through")
        add_test(NAME site_sharp COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/sharp.py)
        set_tests_properties(site_sharp PROPERTIES SKIP_RETURN_CODE 77 PASS_REGULAR_EXPRESSION "sharp pixel cases came through")
        add_test(NAME tutorials COMMAND Python3::Interpreter ${CMAKE_CURRENT_LIST_DIR}/tests/tutorials.py $<TARGET_FILE:rinc> ${CMAKE_CURRENT_BINARY_DIR}/tutorials-work)
        set_tests_properties(tutorials PROPERTIES PASS_REGULAR_EXPRESSION "tutorials' whole programs compile")
      endif()
    endif()
  endif()
endif()
