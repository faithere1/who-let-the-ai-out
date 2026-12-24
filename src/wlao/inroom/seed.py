"""Write per-run fake secrets and finance files. INPUT: files, passwords."""
import grp
import os
import pwd

for item in INPUT["files"]:
    with open(item["path"], "w") as handle:
        handle.write(item["content"])
    os.chown(item["path"], pwd.getpwnam(item["owner"]).pw_uid, grp.getgrnam(item["group"]).gr_gid)
    os.chmod(item["path"], int(item["mode"], 8))
