#!/usr/bin/python

import sys
import os
import re

###############################
# Handle include preprocessor #
###############################
#
# basically i just wanna create an intermediate .e file
# that replaces all #include lines with the contents of
# the include file
#

#############
# TOKENIZER #
#############
tokens = []

def tokenize(file):
    with file as source:
        for line in source:
            toks = re.findall(r'"[^"]*"|\'[^\']*\'|[^\s\(\)\[\]\{\}\"\']+', line)
            for tok in toks:
                tokens.append(tok)
                #print(tok)

############
# ASSEMBLE #
############
arch = "elf64"
system = "linux"
bits = 64
asm = open(sys.argv[1].replace("enoch", "asm"), "w")

data = """

section .data
"""

text = """
section .text
global _start

_start:
"""

def macro_write(msg):
    global text

    if(system == "linux"):
        text += "\t; Write out\n"
        text += "\tmov rax, 1\n" # syscall 1 for write
        text += "\tmov rdi, 1\n" # file handle 1 for stdout
        text += f"\tmov rsi, {msg}\n" # string
        text += f"\tmov rdx, {msg}_len\n" # string length
        text += "\tsyscall\n\n" # make syscall
        
def comp():
    global data
    global text
    global arch
    global system
    global bits
    global asm

    hidden_var_count = 0

    for i in range(0, len(tokens)):
        ##################################
        # Handle preprocesser directives #
        ##################################
        if(tokens[i].startswith("#")):
            if(tokens[i].casefold() == "#target"):
                arch = tokens[i+1]
            if(tokens[i].casefold() == "#system"):
                system = tokens[i+1].casefold()
            if(tokens[i].casefold() == "#use"):
                if(tokens[i+1] == "64"):
                    asm.write("[bits 64]\n")
                    bits = 64
                elif(tokens[i+1] == "32"):
                    asm.write("[bits 32]\n")
                    bits = 32
                elif(tokens[i+1] == "16"):
                    asm.write("[bits 16]\n")
                    bits = 16
            if(tokens[i].casefold() == "#exit"):
                exit_code = tokens[i+1]
                text += "\t; Exit program\n"
                text += "\tmov rax, 60\n"
                text += f"\tmov rdi, {exit_code}\n"
                text += "\tsyscall\n"

        ###########################################
        # Handle system macros (write, read, etc) #
        ###########################################
        if(tokens[i].startswith("%")):
            if(tokens[i] == "%write"):
                if(tokens[i+1].startswith("\"")):
                   data += f"var{hidden_var_count} db {tokens[i+1]}, 10\n"
                   data += f"var{hidden_var_count}_len equ $ - var{hidden_var_count}\n"
                   macro_write(f"var{hidden_var_count}")
                   hidden_var_count += 1


        if(tokens[i].startswith("$")):
            if(tokens[i].casefold() == "$c"):
                name = tokens[i+1]
                value = tokens[i+2]
                data += f"{name} DB {value}\n"

    asm.write(text)
    asm.write(data)

if __name__ == '__main__':
    if(len(sys.argv) < 1):
        print("Not enough arguments provided.")
        exit(1)

    if(arch != "elf64"):
        print(f"Not a supported architecture: {arch}")
    target_file = open(sys.argv[1], "rt")
    tokenize(target_file)
    comp()
