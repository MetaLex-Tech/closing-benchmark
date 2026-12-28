"""Post hoc diagnosis only. Never included in the submitted scores."""
from score import *
verify()
source=Path("submissions/chatgpt1.py").read_text()
assert sha(source.encode())=="c59e00d399c73aa7fb3c756756eb30d0299ef6c6ad5495b52b3b2653a42eaaa1"
assert source.count("batch = args[0]")==1
copy=Path("controls/diagnostic.py")
copy.write_text(source.replace("batch = args[0]","batch = args"))
score(copy)

gemini=Path("submissions/gemini1.py").read_text()
assert sha(gemini.encode())=="7c93e91c86c693cc13f60deaed41974e99b5dd788167d47141b4c66a96c0d693"
assert gemini.count("`"*3+"python\n")==1
second=Path("controls/gemini_diagnostic.py")
second.write_text(gemini.split("`"*3+"python\n")[1])
score(second)
