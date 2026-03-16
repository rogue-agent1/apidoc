#!/usr/bin/env python3
"""apidoc - Generate API docs from Python source code."""
import ast, argparse, os, sys

def extract_docs(filepath):
    with open(filepath) as f:
        tree = ast.parse(f.read())
    
    module_doc = ast.get_docstring(tree)
    classes = []
    functions = []
    
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and not isinstance(getattr(node, '_parent', None), ast.ClassDef):
            func = {'name': node.name, 'doc': ast.get_docstring(node) or '',
                    'args': [], 'decorators': [d.id if isinstance(d, ast.Name) else '' for d in node.decorator_list],
                    'lineno': node.lineno}
            for arg in node.args.args:
                annotation = ast.dump(arg.annotation) if arg.annotation else ''
                if isinstance(arg.annotation, ast.Name): annotation = arg.annotation.id
                elif isinstance(arg.annotation, ast.Constant): annotation = str(arg.annotation.value)
                func['args'].append({'name': arg.arg, 'type': annotation})
            if node.returns:
                if isinstance(node.returns, ast.Name): func['returns'] = node.returns.id
                elif isinstance(node.returns, ast.Constant): func['returns'] = str(node.returns.value)
                else: func['returns'] = ''
            functions.append(func)
        
        elif isinstance(node, ast.ClassDef):
            cls = {'name': node.name, 'doc': ast.get_docstring(node) or '',
                   'methods': [], 'lineno': node.lineno,
                   'bases': [b.id if isinstance(b, ast.Name) else '' for b in node.bases]}
            for item in node.body:
                if isinstance(item, ast.FunctionDef):
                    method = {'name': item.name, 'doc': ast.get_docstring(item) or '',
                             'args': [a.arg for a in item.args.args if a.arg != 'self']}
                    cls['methods'].append(method)
            classes.append(cls)
    
    return {'module_doc': module_doc, 'classes': classes, 'functions': functions}

def render_markdown(filepath, docs):
    lines = [f"# `{os.path.basename(filepath)}`\n"]
    if docs['module_doc']:
        lines.append(docs['module_doc'] + '\n')
    
    if docs['classes']:
        lines.append("## Classes\n")
        for cls in docs['classes']:
            bases = f"({', '.join(cls['bases'])})" if cls['bases'] else ""
            lines.append(f"### `class {cls['name']}{bases}`\n")
            if cls['doc']: lines.append(f"{cls['doc']}\n")
            for m in cls['methods']:
                if m['name'].startswith('_') and m['name'] != '__init__': continue
                args_str = ', '.join(m['args'])
                lines.append(f"#### `{m['name']}({args_str})`\n")
                if m['doc']: lines.append(f"{m['doc']}\n")
    
    if docs['functions']:
        lines.append("## Functions\n")
        for func in docs['functions']:
            if func['name'].startswith('_'): continue
            args = [f"{a['name']}: {a['type']}" if a['type'] else a['name'] for a in func['args']]
            ret = f" → {func['returns']}" if func.get('returns') else ""
            lines.append(f"### `{func['name']}({', '.join(args)}){ret}`\n")
            if func['doc']: lines.append(f"{func['doc']}\n")
    
    return '\n'.join(lines)

def main():
    p = argparse.ArgumentParser(description='API documentation generator')
    p.add_argument('files', nargs='+', help='Python files')
    p.add_argument('-o', '--output', help='Output file')
    p.add_argument('-f', '--format', choices=['markdown','text'], default='markdown')
    args = p.parse_args()

    all_docs = []
    for filepath in args.files:
        if not filepath.endswith('.py'): continue
        docs = extract_docs(filepath)
        all_docs.append(render_markdown(filepath, docs))
    
    output = '\n---\n\n'.join(all_docs)
    if args.output:
        with open(args.output, 'w') as f: f.write(output)
        print(f"Wrote docs to {args.output}")
    else:
        print(output)

if __name__ == '__main__':
    main()
