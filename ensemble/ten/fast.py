"""Emit Quantum assembler. Unroll each three-byte group without a 32-bit shift."""
def routines():
    code="""<decode40>:
        push bp
        mov bp,sp
        push bx
        push cx
        push dx
        push si
        push di
        push es
        mov ax,ds
        mov es,ax
        mov si,4[bp]
        mov di,6[bp]
        mov dx,12[bp]
        mov cx,#5
        cld
<group>:
"""
    for i in range(8):
        off,shift=divmod(i*3,8)
        code+=f'        mov ax,{off}[si]\n'
        if shift:code+=f'    b   data 193,232,{shift}\n'
        code+="""
        and ax,#7
        shl ax,1
        mov bx,8[bp]
        add bx,ax
        and dx,10[bp]
        add dx,0[bx]
        mov ax,dx
        stosw
"""
    return code+"""
        add si,#3
        dec cx
        jz <group_done>
        jmp <group>
<group_done>:
        mov ax,dx
        pop es
        pop di
        pop si
        pop dx
        pop cx
        pop bx
        pop bp
        ret
<vertical>:
        push bp
        mov bp,sp
        push di
        push cx
        push ds
        mov ds,4[bp]
        mov di,6[bp]
        mov ax,8[bp]
        mov cx,10[bp]
<bar_loop>:
        mov 0[di],ax
        add di,#160
        loop <bar_loop>
        pop ds
        pop cx
        pop di
        pop bp
        ret
"""
