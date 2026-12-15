#!/usr/bin/env python3
"""Comprime para int8 (por canal) os pesos de Conv/MatMul de um modelo ONNX, sem mexer nas ativações.
Uso: python3 quantize_weights.py entrada.onnx saida.onnx [tamanho_minimo_do_peso]
Pesos menores que o mínimo ficam em float32 (use 150000 no modelo de rugas: 97% de concordância).
"""
import onnx, numpy as np, sys
from onnx import numpy_helper, helper, TensorProto
src,dst=sys.argv[1],sys.argv[2]
m=onnx.load(src); g=m.graph
inits={i.name:i for i in g.initializer}
done=set(); new_nodes=[]; nq=0
for node in list(g.node):
    if node.op_type=='Conv': idx,axis=1,0
    elif node.op_type=='MatMul': idx,axis=1,1
    else: continue
    if len(node.input)<=idx: continue
    w=node.input[idx]
    if w not in inits or w in done: continue
    W=numpy_helper.to_array(inits[w]).astype(np.float32)
    if W.size<int(sys.argv[3] if len(sys.argv)>3 else 1024): continue
    red=tuple(i for i in range(W.ndim) if i!=axis)
    s=np.abs(W).max(axis=red)/127.0; s[s==0]=1e-8
    shp=[1]*W.ndim; shp[axis]=-1
    q=np.clip(np.round(W/s.reshape(shp)),-127,127).astype(np.int8)
    g.initializer.remove(inits[w])
    g.initializer.extend([numpy_helper.from_array(q,w+'_q'),numpy_helper.from_array(s.astype(np.float32),w+'_s'),numpy_helper.from_array(np.zeros_like(s,dtype=np.int8),w+'_z')])
    new_nodes.append(helper.make_node('DequantizeLinear',[w+'_q',w+'_s',w+'_z'],[w],axis=axis,name=w+'_dq'))
    done.add(w); nq+=1
for n in reversed(new_nodes): g.node.insert(0,n)
onnx.save(m,dst); print(dst,'quantized',nq)
