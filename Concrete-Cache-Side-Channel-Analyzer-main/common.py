import os
import shutil
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent

BINARY_FILE = "binary"
ASSEMBLY_FILE = "assembly"
DATA_PATH = Path(os.environ.get("CCSCA_DATA_DIR", REPO_ROOT / "data"))
LOG_FOLDER = "logs"
STDOUT_FOLDER = "stdout"
STDERR_FOLDER = "stderr"
STDIN_FILE = "stdin"
INPUT_FILE = "input"
ICACHE_FILE = "system.cpu.icache.csv"
DCACHE_FILE = "system.cpu.dcache.csv"
L2_CACHE_FILE = "system.l2.csv"
TARGET_CACHE_FILES = {
    "l1i": ICACHE_FILE,
    "l1d": DCACHE_FILE,
    "l2": L2_CACHE_FILE,
}

JUMP_INSTRUCTION_SET = {
    "jmpq",
    "jmp",
    "je",
    "jne",
    "jg",
    "jge",
    "ja",
    "jae",
    "jl",
    "jle",
    "jb",
    "jbe",
    "jz",
    "jnz",
    "js",
    "jns",
    "jc",
    "jnc",
    "jo",
    "jno",
    "jcxz",
    "jecxz",
    "jrcxz",
    "callq",
    "retq",
}

DEFAULT_GEM5 = REPO_ROOT / "ccsca-gem5" / "build" / "X86" / "gem5.fast"
DEFAULT_GEM5_SCRIPT = (
    REPO_ROOT / "ccsca-gem5" / "configs" / "deprecated" / "example" / "se.py"
)
CPU_TYPE = "--cpu-type=X86TimingSimpleCPU"
L1_CACHE = "--caches"
L2_CACHE = "--l2cache"
MEMORY_TYPE = "--mem-type=SimpleMemory"

OPENSSL_MESSAGE = "abcdefgh"
OPENSSL_IV = "78684b58707275516f70784b4a4a6c56"
OPENSSL_ALGORITHMS = (
    ("-e", "-aes-256-cbc", "-iv", OPENSSL_IV, "-nosalt"),
    ("-e", "-aes-256-ecb", "-iv", OPENSSL_IV, "-nosalt"),
    ("-e", "-des-ede-cbc", "-iv", OPENSSL_IV, "-nosalt"),
    ("-e", "-des-ede3-cbc", "-iv", OPENSSL_IV, "-nosalt"),
    ("-e", "-des-ede3-ecb", "-iv", OPENSSL_IV, "-nosalt"),
    ("-e", "-sm4-cbc", "-iv", OPENSSL_IV, "-nosalt"),
    ("-e", "-cast5-ecb", "-iv", OPENSSL_IV, "-nosalt", "-provider", "legacy"),
    ("-e", "-cast5-cbc", "-iv", OPENSSL_IV, "-nosalt", "-provider", "legacy"),
    ("-e", "-des-cbc", "-iv", OPENSSL_IV, "-nosalt", "-provider", "legacy"),
    ("-e", "-seed-cbc", "-iv", OPENSSL_IV, "-nosalt", "-provider", "legacy"),
    ("-e", "-aria-256-cfb8", "-iv", OPENSSL_IV, "-nosalt"),
)


def _path(value):
    return str(value)


def CREATE_FOLDER(folderpath):
    Path(folderpath).mkdir(parents=True, exist_ok=True)


def COPY_FILE_TO_UUID_PATH(uuid, source):
    shutil.copyfile(source, FILE_PATH(uuid, BINARY_FILE))


def UUID_PATH(uuid):
    return _path(DATA_PATH / uuid)


def STDOUT_PATH(uuid):
    return _path(Path(UUID_PATH(uuid)) / STDOUT_FOLDER)


def STDERR_PATH(uuid):
    return _path(Path(UUID_PATH(uuid)) / STDERR_FOLDER)


def LOG_PATH(uuid):
    return _path(Path(UUID_PATH(uuid)) / LOG_FOLDER)


def INDEX_PATH(uuid, index):
    return _path(Path(LOG_PATH(uuid)) / str(index))


def FILE_PATH(uuid, filename):
    return _path(Path(UUID_PATH(uuid)) / filename)


def FILE_INDEX_PATH(uuid, index, filename):
    return _path(Path(INDEX_PATH(uuid, index)) / filename)


def BINARY_PATH(uuid):
    return FILE_PATH(uuid, BINARY_FILE)


def ASSEMBLY_PATH(uuid):
    return FILE_PATH(uuid, ASSEMBLY_FILE)


def STDIN_PATH(uuid, index):
    return FILE_INDEX_PATH(uuid, index, STDIN_FILE)


def INPUT_PATH(uuid, index):
    return FILE_INDEX_PATH(uuid, index, INPUT_FILE)


def ICACHE_PATH(uuid, index):
    return FILE_INDEX_PATH(uuid, index, ICACHE_FILE)


def DCACHE_PATH(uuid, index):
    return FILE_INDEX_PATH(uuid, index, DCACHE_FILE)


def L2_CACHE_PATH(uuid, index):
    return FILE_INDEX_PATH(uuid, index, L2_CACHE_FILE)


def GET_TEST(test):
    return "enc " + " ".join(OPENSSL_ALGORITHMS[test])


def GET_TEST_PLAIN(test):
    return OPENSSL_ALGORITHMS[test][1]
