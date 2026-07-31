from profoak.modulemap import ModuleMap, normalize_symbol


def test_normalize_plain_ifx():
    assert normalize_symbol("bd_calcoutput_") == ("bd_calcoutput", None)


def test_normalize_gfortran_module_mangling():
    assert normalize_symbol("__beamdyn_MOD_bd_calcoutput") == ("bd_calcoutput", "beamdyn")


def test_normalize_ifx_module_mangling():
    assert normalize_symbol("beamdyn_mp_bd_calcoutput_") == ("bd_calcoutput", "beamdyn")


def test_normalize_gcc_clone_suffix():
    assert normalize_symbol("elastodyn_mod_calculateangularposvelpacc.constprop.0") == \
        ("calculateangularposvelpacc", "elastodyn")


def test_normalize_gcc_double_clone_suffix():
    assert normalize_symbol("__aerodyn_MOD_ad_calcoutput.isra.1.cold.2") == \
        ("ad_calcoutput", "aerodyn")


def test_normalize_unmangled_with_clone_suffix():
    assert normalize_symbol("ed_calcoutput_.constprop.0") == ("ed_calcoutput", None)


def test_attribute_by_prefix():
    m = ModuleMap.load()
    assert m.attribute("AD_CalcOutput") == "AeroDyn"
    assert m.attribute("__beamdyn_MOD_bd_elementmatrixga2") == "BeamDyn"
    assert m.attribute("FAST_Solution_") == "Glue"


def test_attribute_by_fortran_module_when_proc_prefix_unknown():
    # proc name has no known prefix, but the mangled Fortran module names it
    assert ModuleMap.load().attribute("__seastate_MOD_calclocalwave") == "SeaState"


def test_attribute_fallback_other():
    assert ModuleMap.load().attribute("mystery_symbol") == "Other"


def test_attribute_seastate_gridinterp():
    assert ModuleMap.load().attribute("gridinterp4dvecr4") == "SeaState"


def test_is_library():
    m = ModuleMap.load()
    assert m.is_library("dgbsv_") == "LAPACK/BLAS"
    assert m.is_library("_gfortran_matmul_r8") == "Fortran runtime"
    assert m.is_library("memcpy") == "memory"
    assert m.is_library("bd_calcoutput_") is None
    assert m.is_library("_platform_memset") == "memory"
    assert m.is_library("_workq_kernreturn") == "system"


def test_user_extension_wins(tmp_path):
    extra = tmp_path / "extra.yaml"
    extra.write_text("prefix_rules:\n  - {prefix: mystery_, module: MyModule}\n")
    assert ModuleMap.load(extra).attribute("mystery_symbol") == "MyModule"
