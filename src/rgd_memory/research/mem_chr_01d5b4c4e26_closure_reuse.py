"""Borrow exact owned canonical descriptor tokens; narrow fixed grammar.

No external tokens, no data-specific branch, no old support status.
The previous canonical ingress theorem and semantic validators remain.
"""
from __future__ import annotations
import json
from .mem_chr_01d5b4c4e2_meter import current, need, MAX_STATE
from .mem_chr_01d5b4c4e25_closure_codec import SharedCatalog, SAFE_RECORD, DELIMS
from .mem_chr_01d5b4c4e24_fusion import canonical
from . import mem_chr_01d5b4c4e2_mc as mc
from . import mem_chr_01d5b4c4e2_ml as ml

def canonical_input(raw,limit,*,depth,arrays_only=False,spans=False):
    """JSON grammar + sorted keys + exact minimum native spelling length.

    On this unsigned integer / unescaped ASCII token domain every allowed
    JSON atom has a unique shortest spelling. Whitespace or escape syntax
    only increases input length. Reject floats, signed ints, duplicate /
    unsorted keys, unsupported native types, and excessive nesting. Thus
    equality with the minimum length proves canonical bytes without
    allocating a second serialized copy. Raw delimiter scan is safe
    because admitted token strings cannot contain structural delimiters.
    """
    m=current()
    need(type(raw) is bytes and 0<len(raw)<=limit<=MAX_STATE and
         depth in (8,24),"canonical input bound")
    m.model("parse.bytes",len(raw))
    m.model("e24.span_scan",len(raw))
    m.model("e25.domain_walk",len(raw))
    m.reserve(2*len(raw)+depth*24)
    stack=[]
    locations={}
    for match in DELIMS.finditer(raw):
        m.model("e24.delimiter",1)
        c=raw[match.start()]
        if c in (91,123):
            need(not arrays_only or c==91,"array-only domain")
            path=(*stack[-1][0],stack[-1][1]) if stack else ()
            stack.append([path,0,match.start(),c])
            need(len(stack)<=depth+1,"input nesting")
        elif c in (93,125):
            need(bool(stack) and stack[-1][3]==c-2,"delimiter balance")
            path,_,start,kind=stack.pop()
            if spans and kind==91 and ((len(path)==4 and path[:3]==(1,1,2)) or
                (len(path)==6 and path[:3]==(1,1,2) and path[4]==3)):
                need(len(locations)<12,"span count")
                locations[path]=(start,match.end())
        else:
            need(bool(stack),"delimiter comma")
            stack[-1][1]+=1
    need(not stack,"input nesting")
    def invalid(_):
        raise ValueError("unsupported numeric spelling")
    def pairs(items):
        need(not arrays_only and len(items)<=64,"object domain")
        m.model("e25.object_order",2*sum(len(k) for k,_ in items)+len(items))
        need(all(items[i-1][0]<items[i][0] for i in range(1,len(items))),
             "duplicate/unsorted key")
        return dict(items)
    obj=json.loads(raw.decode("ascii"),parse_float=invalid,
                   parse_constant=invalid,object_pairs_hook=pairs)
    def shortest(v,level=0):
        need(level<=depth,"input depth")
        if v is None:
            return 4
        if type(v) is bool:
            return 4 if v else 5
        if type(v) is int:
            need(0<=v<1<<256,"unsigned integer")
            return len(str(v))
        if type(v) is str:
            need(len(v)<=256 and SAFE_RECORD.fullmatch(v) is not None,"ASCII domain")
            return len(v)+2
        if type(v) is list:
            need(len(v)<=64,"array bound")
            return 2+max(0,len(v)-1)+sum(shortest(x,level+1) for x in v)
        if type(v) is dict:
            need(not arrays_only and len(v)<=64,"object bound")
            return 2+max(0,len(v)-1)+sum(shortest(k,level+1)+1+
                       shortest(x,level+1) for k,x in v.items())
        raise ValueError("unsupported native value")
    # Native JSON integer conversion occurs once. The existing bounded
    # raw input and depth scan bound parser staging; shortest() still
    # rejects negative or oversized ints and any non-minimal -0 spelling.
    need(shortest(obj)==len(raw),"non-minimal canonical bytes")
    need(type(obj) is (list if arrays_only else dict),"input root")
    return obj,locations




def _small_int(v,lo,hi):
    need(type(v) is int and lo<=v<=hi,"descriptor integer")
    return len(str(v))


def _vector_length(v,lo,hi,limit):
    need(type(v) is list and 0<len(v)<=limit,"descriptor vector")
    return 2+len(v)-1+sum(_small_int(x,lo,hi) for x in v)


class BorrowedCatalog(SharedCatalog):
    def __init__(self,aliases):
        super().__init__(aliases)
        self.borrowed={}

    def borrow(self,raw,batches,spans,cycle):
        """Positions derived from exact canonical parser and parsed row grammar.

        The only caller is private _open_prior, after canonical admission.
        Whole-row and batch spans are bound by the lexer. A canonical token
        is uniquely determined by the decoded native value and its length;
        calculate positions without re-emitting a 64-character digest.
        """
        m=current()
        need(type(raw) is bytes and type(batches) is list and len(batches)<=3,
             "borrow source")
        root=memoryview(raw)
        def bind(value,a,z,within):
            need(type(value) is str and len(value)<=256 and
                 within[0]<=a<z<=within[1] and z-a==len(value)+2 and
                 raw[a]==raw[z-1]==34,"borrowed canonical token span")
            if value not in self.borrowed:
                need(len(self.borrowed)<32,"borrowed token count")
                m.model("e26.borrow_span",2)
                # Raw owner is retained. Only the view and key reference
                # are added, not another encoded copy of the value.
                m.own("borrowed_token_view",64,cycle)
                self.borrowed[value]=root[a:z]
        for i,b in enumerate(batches):
            need(type(b) is list and len(b)==4 and b[2] is False and
                 type(b[3]) is list and 1<=len(b[3])<=3,"batch shape")
            cut,origin,_,rows=b
            n=_small_int(cut,4,12)
            need(type(origin) is str and len(origin)==64,"origin shape")
            bp=(1,1,2,i); bounds=spans[bp]
            start=bounds[0]+1+n+1
            bind(origin,start,start+66,bounds)
            for k,r in enumerate(rows):
                need(type(r) is list and len(r)==6,"row shape")
                q,w,codes,ords,h,retired=r
                need(type(q) is str and q in ("x","y","z") and
                     type(h) is str and len(h)==64,"row tokens")
                m.model("e26.borrow_span",len(codes)+len(ords)+4
                        if type(codes) is list and type(ords) is list else 4)
                size1=_vector_length(codes,1,10,12)
                size2=_vector_length(ords,1,12,4)
                rp=(*bp,3,k); rb=spans[rp]
                a=rb[0]+1
                bind(q,a,a+3,rb)
                hpos=a+3+1+_small_int(w,0,100)+1+size1+1+size2+1
                bind(h,hpos,hpos+66,rb)
        if self.borrowed:
            m.nine("BORROWED_TOKENS",cycle,count=len(self.borrowed))

    def quoted(self,v,cycle):
        m=current()
        need(type(v) is str and len(v)<=256,"descriptor token")
        if v in self.borrowed:
            m.model("e25.token_lookup",len(v))
            m.model("e21.alias")
            return self.borrowed[v]
        return super().quoted(v,cycle)


def review_splice(raw,fence,cut,rows):
    """One exact boundary scan; immutable shared compact prefix/suffix."""
    m=current()
    need(type(raw) is bytes and raw.startswith(b'["MC1",') and raw.endswith(b",null]")
         and type(fence) is int and 0<=fence<cut<=12,"review splice domain")
    stop=min(len(raw),128)
    m.model("e21.lex",stop)
    end=-1
    for _ in range(5):
        end=raw.find(b",",end+1,stop)
        need(end>=0,"review prefix")
    start=end+1
    end=raw.find(b",",start,stop)
    need(end>start,"review fence field")
    oldraw=str(fence).encode("ascii")
    m.model("e21.compare",len(oldraw)+end-start)
    need(raw[start:end]==oldraw,"review fence binding")
    newraw=canonical(cut,16)
    m.own("fence_bytes",len(newraw),cut)
    rraw=canonical([cut,False,[[r.q,r.weight,list(r.codes),list(r.ordinals)] for r in rows]],mc.MAX_COMPACT)
    m.own("review_bytes",len(rraw),cut)
    prefix=(memoryview(raw)[:start],newraw,memoryview(raw)[end:-5])
    return (*prefix,rraw,b"]"),(*prefix,b"null",b"]")


