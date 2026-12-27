"""Keep only the LEXICON's public launch command for the small score disk."""
from PIL import Image

def public_command(frame):
    # A short /pipe listing can leave login fields higher on the screen.
    line=frame.crop((0,230,128,240))
    out=Image.new(frame.mode,frame.size,line.getpixel((127,0)))
    out.paste(line.resize((512,40),0),(64,100))
    return out
