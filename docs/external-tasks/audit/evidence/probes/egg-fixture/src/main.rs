use egg::{rewrite,AstSize,EGraph,Extractor,RecExpr,Runner,SymbolLang};
use std::{cell::Cell,rc::Rc};
fn main(){
    let mut g = EGraph::<SymbolLang, ()>::default();
    let f_a = g.add_expr(&"(f a)".parse().unwrap());
    let f_b = g.add_expr(&"(f b)".parse().unwrap());
    let a = g.add_expr(&"a".parse().unwrap());
    let b = g.add_expr(&"b".parse().unwrap());
    g.rebuild();
    g.union(a,b);
    println!("parent congruence while pending: {}",g.find(f_a)==g.find(f_b));
    g.rebuild();
    println!("parent congruence after rebuild: {}",g.find(f_a)==g.find(f_b));
    let expr: RecExpr<SymbolLang>="(f a)".parse().unwrap();
    let hits = Rc::new(Cell::new(0));
    let counter = hits.clone();
    let first = Runner::<SymbolLang,()>::default().with_iter_limit(1).with_expr(&expr)
        .with_hook(move |_| { counter.set(counter.get()+1); Ok(()) }).run(&[][..]);
    let root = first.roots[0];
    let value = Extractor::new(&first.egraph,AstSize).find_best(root).1;
    println!("first: root={root} extraction={value} hooks={}",hits.get());
    let restored = Runner::<SymbolLang,()>::default().with_iter_limit(1).with_egraph(first.egraph.clone()).run(&[][..]);
    let recovered = Extractor::new(&restored.egraph,AstSize).find_best(root).1;
    println!("recovered graph: extraction={recovered} runner roots={} hooks={}",restored.roots.len(),hits.get());
    let rules = [rewrite!("g-f"; "(g ?a)" => "(f ?a)"), rewrite!("f-a"; "(f ?a)" => "?a")];
    let expr: RecExpr<SymbolLang> = "(g a)".parse().unwrap();
    for limit in [1,2] {
        let r = Runner::<SymbolLang,()>::default().with_iter_limit(limit).with_expr(&expr).run(&rules);
        let value = Extractor::new(&r.egraph,AstSize).find_best(r.roots[0]).1;
        println!("limit={limit} extraction={value} iterations={}",r.iterations.len());
    }
}
