"""Apply the square crop and LANCZOS resize already used in crop_birds.py."""
from PIL import Image,ImageOps
def prepare_for_search(source,destination):
    """Fit the entire uploaded image into the extractor's 300x300 input."""
    with Image.open(source) as uploaded:
        original_size=uploaded.size
        oriented=ImageOps.exif_transpose(uploaded)
        oriented_size=oriented.size
        if oriented.mode in ('RGBA','LA') or 'transparency' in oriented.info:
            rgba=oriented.convert('RGBA')
            image=Image.new('RGB',rgba.size,'white')
            image.paste(rgba,mask=rgba.getchannel('A'))
        else:image=oriented.convert('RGB')
        scale=min(300/image.width,300/image.height)
        resized_size=(max(1,min(300,round(image.width*scale))),max(1,min(300,round(image.height*scale))))
        resized=image.resize(resized_size,Image.Resampling.LANCZOS)
        left=(300-resized.width)//2;top=(300-resized.height)//2
        normalized=Image.new('RGB',(300,300),'white')
        normalized.paste(resized,(left,top))
        normalized.save(destination,format='PNG')
    return {'original_size':original_size,'oriented_size':oriented_size,'resized_size':resized_size,'padding':[left,top,300-resized.width-left,300-resized.height-top],'target_size':[300,300],'method':'LANCZOS fit with white padding','mirrored':False,'crop_box':None}

def prepare(source,destination,bbox=None,mirror=False):
    image=Image.open(source).convert('RGB');original_size=image.size
    if bbox is None:
        if image.size!=(300,300):raise ValueError('Ảnh chưa là 300 × 300. Hãy nhập x, y, rộng và cao của vùng chim để crop như Chương 1.')
        crop_box=None
    else:
        x,y,w,h=map(float,bbox)
        if x<0 or y<0 or w<=0 or h<=0 or x+w>image.width or y+h>image.height:raise ValueError('Khung bao phải nằm trong ảnh và có kích thước dương.')
        center_x=x+w/2;center_y=y+h/2
        side=int(min(max(w,h)*(1+2*.15),image.width,image.height))
        if side<1:raise ValueError('Vùng crop quá nhỏ.')
        left=int(center_x-side/2);top=int(center_y-side/2)
        if left<0:left=0
        if top<0:top=0
        if left+side>image.width:left=image.width-side
        if top+side>image.height:top=image.height-side
        crop_box=(left,top,left+side,top+side)
        image=image.crop(crop_box).resize((300,300),Image.Resampling.LANCZOS)
    if mirror:image=ImageOps.mirror(image)
    image.save(destination,format='PNG')
    return {'original_size':original_size,'bbox':bbox,'crop_box':crop_box,'margin':.15,'target_size':[300,300],'mirrored':mirror}
