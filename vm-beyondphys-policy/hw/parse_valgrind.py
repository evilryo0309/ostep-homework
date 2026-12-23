import gzip

input_file = "trace.txt"
output_file = "vpn_trace.txt"
full_output_file = "vpn_trace_full.txt.gz"

vpns = []
MAX_ACCESSES = 5000

with open(input_file, "r") as f:
    for line in f:
        line = line.strip()
        if line.startswith(("I", "L", "S", "M")):
            parts = line.split()
            if len(parts) >= 2:
                addr_str = parts[1].split(",")[0]
                try:
                    addr = int(addr_str, 16)
                    vpn = addr >> 12
                    vpns.append(str(vpn))
                except ValueError:
                    continue

with open(output_file, "w") as out_f:
    out_f.write("\n".join(vpns[:MAX_ACCESSES]))

# mtime=0 makes the same trace give the same file.
with open(full_output_file, "wb") as raw, gzip.GzipFile(fileobj=raw, filename="", mode="wb", mtime=0) as out_f:
    out_f.write("\n".join(vpns).encode())

print("successfully parsed VPNs and saved to", output_file, "and", full_output_file)
