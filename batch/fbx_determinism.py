"""Normalize Blender's volatile binary-FBX creation timestamp metadata."""

from pathlib import Path
import struct


_FIXED_TIMESTAMP = {
    b"Year": 2020,
    b"Month": 1,
    b"Day": 1,
    b"Hour": 0,
    b"Minute": 0,
    b"Second": 0,
    b"Millisecond": 0,
}


_SCALAR_SIZES = {b"Y": 2, b"C": 1, b"I": 4, b"F": 4, b"D": 8, b"L": 8}
_ARRAY_TYPES = frozenset({b"f", b"d", b"l", b"i", b"b", b"c"})


def _property(data, offset):
    kind = bytes(data[offset : offset + 1])
    value_offset = offset + 1
    if kind in _SCALAR_SIZES:
        size = _SCALAR_SIZES[kind]
        value = (
            struct.unpack_from("<q", data, value_offset)[0]
            if kind == b"L"
            else None
        )
        return (kind, value_offset, value), value_offset + size
    if kind in _ARRAY_TYPES:
        _length, _encoding, byte_length = struct.unpack_from(
            "<III", data, value_offset
        )
        return (kind, value_offset, None), value_offset + 12 + byte_length
    if kind in {b"S", b"R"}:
        byte_length = struct.unpack_from("<I", data, value_offset)[0]
        start = value_offset + 4
        return (kind, start, bytes(data[start : start + byte_length])), start + byte_length
    raise RuntimeError(f"Unsupported binary FBX property type: {kind!r}.")


def _node(data, offset, version):
    wide = version >= 7500
    header_size = 25 if wide else 13
    integer_format = "<QQQ" if wide else "<III"
    end_offset, property_count, _property_bytes = struct.unpack_from(
        integer_format, data, offset
    )
    name_length = data[offset + header_size - 1]
    if end_offset == 0:
        return None, offset + header_size
    name_start = offset + header_size
    name = bytes(data[name_start : name_start + name_length])
    cursor = name_start + name_length
    properties = []
    for _index in range(property_count):
        prop, cursor = _property(data, cursor)
        properties.append(prop)
    children = []
    null_record_start = end_offset - header_size
    while cursor < null_record_start:
        child, cursor = _node(data, cursor, version)
        if child is None:
            break
        children.append(child)
    return (name, properties, children), end_offset


def _top_level_nodes(data):
    version = struct.unpack_from("<I", data, 23)[0]
    cursor = 27
    nodes = []
    while cursor < len(data):
        node, following = _node(data, cursor, version)
        if node is None:
            break
        nodes.append(node)
        cursor = following
    return nodes


def _normalize_object_ids(data):
    nodes = _top_level_nodes(data)
    identifiers = []
    for section_name in (b"Documents", b"Objects"):
        section = next((node for node in nodes if node[0] == section_name), None)
        if section is None:
            raise RuntimeError(
                f"Binary FBX is missing the {section_name.decode('ascii')} section."
            )
        for child in section[2]:
            if child[1] and child[1][0][0] == b"L":
                identifiers.append(child[1][0][2])
    if not identifiers or len(identifiers) != len(set(identifiers)):
        raise RuntimeError("Binary FBX object identifiers are missing or duplicated.")
    mapping = {
        identifier: 1_000_000 + index
        for index, identifier in enumerate(identifiers, start=1)
    }

    def rewrite(node):
        for kind, value_offset, value in node[1]:
            if kind == b"L" and value in mapping:
                struct.pack_into("<q", data, value_offset, mapping[value])
        for child in node[2]:
            rewrite(child)

    for node in nodes:
        rewrite(node)


def normalize_binary_fbx(path):
    """Normalize volatile timestamps and hashed IDs without changing geometry."""
    target = Path(path)
    data = bytearray(target.read_bytes())
    if not data.startswith(b"Kaydara FBX Binary"):
        raise RuntimeError(f"Expected a binary FBX file: {target}")
    _normalize_object_ids(data)
    header_limit = min(len(data), 1024)
    for label, value in _FIXED_TIMESTAMP.items():
        index = data.find(label, 0, header_limit)
        if index < 0 or data.find(label, index + 1, header_limit) >= 0:
            raise RuntimeError(
                f"FBX header has an unexpected {label.decode('ascii')} field count."
            )
        type_index = index + len(label)
        if data[type_index] != ord("I"):
            raise RuntimeError(
                f"FBX header field {label.decode('ascii')} is not an integer."
            )
        value_index = type_index + 1
        data[value_index : value_index + 4] = struct.pack("<i", value)
    target.write_bytes(data)
    return target
