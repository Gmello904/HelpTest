p="patch_public.py"
s=open(p,encoding="utf-8").read()
old="        return f.read()\n"
new="        t = f.read()\n        return t if t.endswith(\"\\n\") else t + \"\\n\"\n"
assert old in s
open(p,"w",encoding="utf-8",newline="\n").write(s.replace(old,new))