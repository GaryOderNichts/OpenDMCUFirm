# hexconv.py: convert motorola S19-style SREC to the DMCU hex format
# This file is part of OpenDMCUFirm

import sys


def fail(lnum, message):
    print(f'Error ({lnum}): {message}')
    sys.exit(1)


def convert(lines):
    out = []
    for lnum, line in enumerate(lines):
        line = line.strip()
        if not line:
            continue

        if line[0] != 'S':
            fail(lnum, f'Invalid record start: {line[0]}')

        type = line[1:2]
        if type not in ('0', '1', '5', '9'):
            fail(lnum, f'Invalid record type: {type}. Not S19-style?')

        try:
            byte_count = int(line[2:4], 16)
        except ValueError:
            fail(lnum, 'Invalid byte count')

        # byte count covers address (2), data and checksum (1)
        checksum_start = byte_count*2 + 2
        if byte_count < 3 or len(line) != checksum_start + 2:
            fail(lnum, 'Invalid record length')

        try:
            address = int(line[4:8], 16)
            data = bytes.fromhex(line[8:checksum_start])
            checksum = int(line[checksum_start:checksum_start+2], 16)
            record = bytes.fromhex(line[2:checksum_start])
        except ValueError:
            fail(lnum, 'Invalid hex digits')

        # calculate checksum
        if checksum != 0xFF - (sum(record) & 0xFF):
            fail(lnum, 'Invalid checksum')

        # write data records
        if type == '1':
            out.append(f'@{address:04X}' + ''.join(f' {b:02X}' for b in data) + '\n')

    # append null term at the end
    out.append('\0')
    return ''.join(out)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        print(f'Usage: {sys.argv[0]} in.s19 out.d.hex')
        sys.exit(1)

    with open(sys.argv[1], 'r') as infile:
        result = convert(infile.readlines())

    # Only write the output once the whole input was valid, so a failed
    # conversion never leaves a truncated firmware file behind
    with open(sys.argv[2], 'w', newline='') as outfile:
        outfile.write(result)
