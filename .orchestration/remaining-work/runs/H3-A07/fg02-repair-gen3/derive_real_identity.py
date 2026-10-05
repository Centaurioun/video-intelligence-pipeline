"""Offline first-principles derivation for the deterministic real capture fixture.

This script deliberately imports no repository code and calls no capture or
projection runtime. It reproduces the documented fixture bytes and canonical
identity document from fixed construction values using only the standard
library.
"""
import hashlib
import json
import struct


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def blob(magic, payload):
    return struct.pack(">II", magic, 8 + len(payload)) + payload


info = b'<?xml version="1.0"?><plist version="1.0"><dict/></plist>'
resources = b'<?xml version="1.0"?><plist version="1.0"><dict><key>files</key><dict/></dict></plist>'
requirements = blob(0xFADE0C01, b"SYNTHETIC_REQUIREMENTS_PREIMAGE")
entitlements = blob(0xFADE7171, info)
der = blob(0xFADE7172, b"\x30\x00")
cms = blob(0xFADE0B01, b"SYNTHETIC_CMS_PREIMAGE")
identifier = b"synthetic\x00"
hash_offset = 44 + len(identifier) + 7 * 32
cd_length = hash_offset + 32
signature_length = 52 + cd_length + sum(map(len, (requirements, entitlements, der, cms)))
header = struct.pack("<IiiIIIII", 0xFEEDFACF, 0x0100000C, 0, 2, 1, 16, 0, 0)
command = struct.pack("<IIII", 0x1D, 16, 512, signature_length)
code = (header + command).ljust(512, b"\x00")
special = {
    1: hashlib.sha256(info).digest(),
    2: hashlib.sha256(requirements).digest(),
    3: hashlib.sha256(resources).digest(),
    4: bytes(32),
    5: hashlib.sha256(entitlements).digest(),
    6: bytes(32),
    7: hashlib.sha256(der).digest(),
}
code_directory = struct.pack(
    ">9I4BI", 0xFADE0C02, cd_length, 0x20001, 0, hash_offset, 44,
    7, 1, 512, 32, 2, 0, 12, 0,
)
code_directory += identifier + b"".join(special[i] for i in range(7, 0, -1))
code_directory += hashlib.sha256(code).digest()
blobs = ((0, code_directory), (2, requirements), (5, entitlements), (7, der), (0x10000, cms))
offset = 52
entries = []
for kind, raw in blobs:
    entries.append(struct.pack(">II", kind, offset))
    offset += len(raw)
superblob_index = struct.pack(">III", 0xFADE0CC0, offset, 5) + b"".join(entries)
executable = code + superblob_index + b"".join(raw for _, raw in blobs)

members = {
    "code_directory": "CodeDirectory",
    "code_resources": "CodeResources",
    "der_entitlements_blob": "DER-Entitlements.blob",
    "entitlements_blob": "Entitlements.blob",
    "executable_code_region": "executable-code-region.bin",
    "identity": "identity.json",
    "info_plist": "Info.plist",
    "superblob_index": "superblob-index.bin",
}
mapping = {
    "code_directory": "LC_CODE_SIGNATURE.superblob.type=CodeDirectory",
    "code_resources": "Contents/_CodeSignature/CodeResources",
    "der_entitlements_blob": "LC_CODE_SIGNATURE.superblob.type=DER-Entitlements",
    "entitlements_blob": "LC_CODE_SIGNATURE.superblob.type=Entitlements",
    "executable_code_region": "Contents/MacOS/StageBSandboxRunner@[0,codeLimit)",
    "identity": "S9/identity.json",
    "info_plist": "Contents/Info.plist",
    "superblob_index": "Contents/MacOS/StageBSandboxRunner@LC_CODE_SIGNATURE.dataoff[0,52)",
}
document = {
    "schema_version": "G0_S9_IDENTITY_V1",
    "members": members,
    "source_member_mapping": mapping,
    "code_directory_identity": {
        "sha256": sha(code_directory),
        "code_limit": 512,
        "page_size": 4096,
        "code_slot_sha256": [sha(code[:512])],
        "special_slot_sha256": [
            {"slot": slot, "sha256": special[-slot].hex() if slot != -4 and slot != -6 else None}
            for slot in range(-1, -8, -1)
        ],
    },
    "requirements_blob_sha256": sha(requirements),
    "cms_signature_blob_sha256": sha(cms),
    "n4a_boundary_primitive": {
        "format": "N4A_BOUNDARY_PRIMITIVE_V1",
        "renderer_input_sha256": "9" * 64,
        "renderer_input_octets": 12,
        "signer_entitlements_sha256": "a" * 64,
        "signer_entitlements_octets": 5,
    },
}


def ordered(value):
    if isinstance(value, dict):
        return {key: ordered(value[key]) for key in sorted(value, key=lambda item: item.encode("utf-8"))}
    if isinstance(value, list):
        return [ordered(item) for item in value]
    return value


canonical = json.dumps(ordered(document), ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")
print("fixture executable bytes:", len(executable))
print("requirements blob sha256:", sha(requirements))
print("cms blob sha256:", sha(cms))
print("code directory sha256:", sha(code_directory))
print("code slot sha256:", sha(code[:512]))
print("special slot sha256:", [document["code_directory_identity"]["special_slot_sha256"]])
print("canonical length:", len(canonical))
print("canonical sha256:", sha(canonical))
print("canonical bytes:")
print(canonical.decode("utf-8"))
