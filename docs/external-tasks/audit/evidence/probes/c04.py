import gc
import numpy as np
import torch
from tokenizers import Tokenizer, Padding, models, pre_tokenizers, processors

tokenizer=Tokenizer(models.WordLevel({"[UNK]":0,"[PAD]":1,"a":2,"b":3,"c":4,"[CLS]":5,"[SEP]":6},unk_token="[UNK]"))
tokenizer.pre_tokenizer=pre_tokenizers.Whitespace()
tokenizer.post_processor=processors.TemplateProcessing(single=[{"ids":[5]},{"seq":"A"},{"ids":[6]}],pair=[{"ids":[5]},{"seq":"A"},{"ids":[6]},{"seq":"B","type_id":1},{"ids":[6],"type_id":1}])
tokenizer.padding=Padding(direction="left",pad_id=1,pad_type_id=7)
compiled=tokenizer.compile()
inputs=["a",("a b","c")]
for name,kw in [("inherited",{}),("off",{"padding":None}),("short fixed",{"padding":Padding(length=4,pad_id=1,pad_type_id=7)})]:
    rows=compiled.encode_batch(inputs,**kw)
    print(name,[(x.ids,x.type_ids,x.attention_mask) for x in rows])
print("empty",compiled.encode_batch([]))
print("two empty",[x.ids for x in compiled.encode_batch(["",""],add_special_tokens=False,padding=None)])
print("offsets",hasattr(rows[0],"offsets"))
for field in ["ids_dlpack","type_ids_dlpack","attention_mask_dlpack"]:
    p=getattr(compiled.encode_batch(inputs)[1],field)
    no_version=torch.from_dlpack(p.__dlpack__())
    versioned=torch.from_dlpack(p.__dlpack__(max_version=(1,0)))
    other=np.from_dlpack(p)
    del p
    gc.collect()
    no_version[0]=99
    print(field,"legacy",no_version.tolist(),"versioned",versioned.tolist(),"numpy",other.tolist())
