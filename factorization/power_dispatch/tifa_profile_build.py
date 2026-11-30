"""Build an isolated diagnostic dispatch and ECM prepass over the unmodified stock archive."""
import json
import shlex
import subprocess

from tifa_build import HERE, TIFA, OUT, BINARY, ident, substitute

DIAG = OUT / "attribution"
PROFILE = DIAG / "profile"
STAGES = "dispatch tdiv prime power word squfof plan prepass mont_pm1 mont_ecm gmp_pm1 gmp_pp1 gmp_ecm siqs".split()


def wrap(src, call, stage, copies=1):
    assert src.count(call) == copies, call
    return src.replace(call, f"PF_EXPR({stage}, {call})")


def main():
    DIAG.mkdir(parents=True,exist_ok=True)
    frozen = json.loads((HERE/"tifa_build.json").read_text())
    assert ident(BINARY) == frozen["driver_hash"]
    src = TIFA / "tifa_factor-0.5.2/lib"
    dispatch, schedule = src/"algo/src/tifa_factor.c", src/"utils/src/ecm_schedule.c"
    assert frozen["paths"][str(dispatch)] == ident(dispatch)
    h = HERE / "tifa_profile.h"
    s = dispatch.read_text()
    s = substitute(s,"    if (mode > FIND_COMPLETE_FACTORIZATION)", "    PF_SCOPE(DISPATCH);\n    if (mode > FIND_COMPLETE_FACTORIZATION)")
    for call,stage in [
        ("tdiv(tfactors, tmultis, n,\n                         tdiv_only ? TFACTOR_NPRIMES_TDIV\n                                   : TFACTOR_NPRIMES_PRE_TDIV)","TDIV"),
        ("MPZ_IS_PRIME(n)","PRIME"),("MPZ_IS_PRIME(rootn)","PRIME"),
        ("mpz_perfect_power_p(n)","POWER"),("mpz_root(rootn, n, k)","POWER"),
        ("factor_with_u64(factors, multis, n, mode)","WORD"),
        ("squfof_impl(factors, multis, n, &params, mode)","SQUFOF"),
        ("pthread_once(&ecm_schedule_once, build_ecm_schedule)","PLAN"),
        ("ecm_schedule_prepass(g, n, schedule, budget, max_bits)","PREPASS"),
        ("p_minus_1_impl(found, NULL, n, &pm1_params, SINGLE_RUN)","GMP_PM1"),
        ("p_plus_1_impl(found, NULL, n, &pp1_params, SINGLE_RUN)","GMP_PP1"),
        ("ecm_impl(found, NULL, n, &params, FIND_SOME_FACTORS)","GMP_ECM"),
        ("siqs_impl(factors, multis, n, &params, mode)","SIQS"),
    ]: s = wrap(s,call,stage)
    s = wrap(s,"pthread_once(&wide_ecm_schedule_once, build_wide_ecm_schedule)","PLAN",2)
    (DIAG/"tifa_factor.c").write_text(s)
    s = schedule.read_text()
    a = s.index("bool ecm_schedule_prepass(")
    b = s.index("//---------------------",a)
    body = wrap(s[a:b],"mont_pm1(g, n, 2, schedule->pm1_plan)","MONT_PM1")
    body = wrap(body,"run_levels(g, n, schedule, &it)","MONT_ECM")
    (DIAG/"ecm_schedule.c").write_text(s[:a]+body+s[b:])
    flags_file = TIFA/"build/lib/CMakeFiles/tifa_objects.dir/flags.make"
    flags = {x.split(" = ",1)[0]:shlex.split(x.split(" = ",1)[1])
             for x in flags_file.read_text().splitlines() if x.startswith("C_")}
    cmds=[]
    for name in (dispatch.name,schedule.name):
        obj = DIAG/(name+".o")
        command=["/usr/bin/clang",*flags["C_INCLUDES"],*flags["C_FLAGS"],"-include",str(h),"-c",str(DIAG/name),"-o",str(obj)]
        subprocess.run(command,check=True)
        cmds.append(command)
    driver = OUT/"driver.c"
    s = driver.read_text()
    s = substitute(s,"static int use_tifa;", """static int use_tifa;
uint64_t profile_time[STAGE_COUNT], profile_calls[STAGE_COUNT], profile_last;
int profile_active = -1;""")
    s = substitute(s,"    uint64_t start = ticks(CLOCK_MONOTONIC);\n    uint64_t cpu", """    if (profile_active != -1) abort();
    memset(profile_time,0,sizeof(profile_time));
    memset(profile_calls,0,sizeof(profile_calls));
    uint64_t start = ticks(CLOCK_MONOTONIC);
    uint64_t cpu""")
    s = substitute(s,'PRIu64 "\\t%u\\t%u\\t%u\\n", attempt','PRIu64 "\\t%u\\t%u\\t%u", attempt')
    s = substitute(s,"    mpz_clear(divisor);", """    if (profile_active != -1) abort();
    for (int i=0; i<STAGE_COUNT; i++) printf("\\t%" PRIu64 ",%" PRIu64,profile_calls[i],profile_time[i]);
    putchar('\\n');
    mpz_clear(divisor);""")
    gen_driver = DIAG/"driver.c"
    gen_driver.write_text(s)
    command = frozen["command"][:]
    command[1:1]=["-include",str(h),"-I"+str(OUT)]
    command[command.index(str(driver))]=str(gen_driver)
    i = command.index(frozen["archive"])
    command[i:i] = [str(DIAG/(p.name+".o")) for p in (dispatch,schedule)]
    command[-1] = str(PROFILE)
    subprocess.run(command,check=True)
    cmds.append(command)
    paths=[dispatch,schedule,BINARY,PROFILE,h,HERE/"tifa_profile_build.py",flags_file,gen_driver,DIAG/dispatch.name,DIAG/schedule.name]
    receipt = dict(stages=STAGES,commands=cmds,sha256={str(p):ident(p) for p in paths})
    (HERE/"tifa_profile_build.json").write_text(json.dumps(receipt,indent=2)+"\n")


if __name__ == "__main__": main()
