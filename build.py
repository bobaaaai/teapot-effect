"""Build the native kernel with the pinned Zig C compiler."""
from pathlib import Path
import subprocess,sys,os
root=Path(__file__).parent.resolve()
out='solver.dll' if os.name=='nt' else 'solver.so'
subprocess.run([sys.executable,'-m','ziglang','cc','-O3','-ffp-contract=off',
                '-shared','solver.c','-o',out],check=True,cwd=root)
