__version__ = '0.0.1'

import os
import ast

def _remove_root_dir(abspath: str) -> str:
    return "/".join(abspath.split("/")[:-1])

def prettify_glossary(glossary : list[dict]) -> str:
    # TODO - create a pretty version of the glossary
    return ""

def make_glossary(start_directory: str, as_json:bool = False) -> list[dict]:
    """
    This function creates the glossary.

    All glossaries are of the form:

    {Code} - The definition of the function or class.
    {Files present in} - The files the function or class is used in.
    {Summary} - A summary describing the function or class.  For classes,
    methods will be have their own summaries in addition to an overall class
    summary.

    Parameters
    ----------
    start_directory: str - the root directory of the project.  All subdirectories are traversed
    from here.

    Returns
    -------
    A list of dictionaries with the following keys:
    {file: [{"code": {code}, "files_present_in": {files present in}, "summary": {summary}}, ...]}
    """
    if start_directory in ["", ".", "./", " "]:
        abspath = os.getcwd()
        os.chdir("..")
        start_directory = abspath.split("/")[-1]
    else:
        abspath = os.path.abspath(start_directory)
    glossary = []
    abspath_no_root = _remove_root_dir(abspath)
    for root, dirs, files in os.walk(start_directory):
        for file_name in files:
            full_file_path = os.path.join(abspath_no_root, root, file_name)
            if full_file_path.endswith(".py"):
                relpath = os.path.join(root, file_name)
                glossary.append(process_file(start_directory, abspath, full_file_path, relpath))
    if as_json:
        return glossary
    else:
        return prettify_glossary(glossary)

def get_raw_function(function: dict, raw_text: str) -> str:
    """
    Get the full function definition
    """
    lines = raw_text.split("\n")
    start_index = function["line_number"]-1
    func_def = lines[start_index:]
    value = ""
    offset = 0
    while not "return" in value:
        value = func_def[offset]
        offset += 1

    end_index = start_index + offset
    return "\n".join(lines[start_index: end_index])
    
def parse_file(full_file_path: str) -> dict:
    with open(full_file_path, "r") as _file:
        raw_text = _file.read()
        tree = ast.parse(raw_text)

    functions = []
    classes = []

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            functions.append({
                "name": node.name,
                "args": [arg.arg for arg in node.args.args],
                "line_number": node.lineno
            })
        elif isinstance(node, ast.ClassDef):
            class_info = {
                "name": node.name,
                "line_number": node.lineno,
                "methods": []
            }
            for item in node.body:
                if isinstance(item, ast.FunctionDef):
                    class_info["methods"].append({
                        "name": item.name,
                        "args": [args.arg for arg in item.args.args],
                        "line_number": item.lineno
                    })
            classes.append(class_info)

    code_functions = []
    for index, function in enumerate(functions):
        code_functions.append({
            "name": functions[index]["name"],
            "code": get_raw_function(function, raw_text)
        })
        
    # TODO - add raw definitions for classes
    return code_functions

def traverse_codebase(start_directory: str, function_name: str) -> list:
    if start_directory in ["", ".", "./", " "]:
        abspath = os.getcwd()
        os.chdir("..")
        start_directory = abspath.split("/")[-1]
    else:
        abspath = os.path.abspath(start_directory)
    abspath_no_root = _remove_root_dir(abspath)
    files_in = []
    for root, dirs, files in os.walk(start_directory):
        for file_name in files:
            full_file_path = os.path.join(abspath_no_root, root, file_name)
            if full_file_path.endswith(".py"):
                with open(full_file_path, "r") as f:
                    if function_name in f.read():
                        files_in.append(full_file_path)    
    return files_in
    
def process_file(start_directory, abspath, full_file_path, relpath):
    file_repr = {}
    functions = parse_file(full_file_path)
    file_repr[full_file_path] = []
    for function in functions:
        file_repr[full_file_path].append({
            "code": function["code"],
            "files_present_in": traverse_codebase(
                start_directory, function["name"]
            )
        })
    return file_repr
