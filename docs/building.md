# Build OpenFAST for profiling

profoak needs a binary that is optimized and keeps symbols. Use these flags.

## Requirements

- Keep debug symbols: `-g`.
- Keep optimization: `-O2` (do not profile `-O0`; it has different hotspots).
- Keep frame pointers. Without them, stack traces break.
- Do not strip the binary.

## macOS (gfortran)

    cmake .. -DCMAKE_BUILD_TYPE=RelWithDebInfo \
      -DCMAKE_Fortran_FLAGS="-fno-omit-frame-pointer"
    make -j openfast

## Kestrel (ifx)

    module load intel-oneapi-compilers/2024.1.0
    cmake .. -DCMAKE_BUILD_TYPE=RelWithDebInfo \
      -DCMAKE_Fortran_FLAGS="-fno-omit-frame-pointer" \
      -DCMAKE_Fortran_COMPILER=ifx
    make -j openfast

## Verify

    profoak check /path/to/openfast

The check passes when the binary has OpenFAST symbols.
