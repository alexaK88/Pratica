/** Convert a phone photo to a compact JPEG in the browser, stripping metadata. */
export async function normalizePhoto(file:File):Promise<File>{
 if(!file.type.startsWith('image/')||file.size>20*1024*1024)throw Error('Choose an image smaller than 20 MiB.');
 const url=URL.createObjectURL(file);
 try{
  const image=new Image();image.src=url;
  await image.decode();
  if(!image.naturalWidth||!image.naturalHeight)throw Error('Could not read the photo.');
  const scale=Math.min(1,2400/Math.max(image.naturalWidth,image.naturalHeight));
  const canvas=document.createElement('canvas');canvas.width=Math.max(1,Math.round(image.naturalWidth*scale));canvas.height=Math.max(1,Math.round(image.naturalHeight*scale));
  const ctx=canvas.getContext('2d');if(!ctx)throw Error('Photo preparation unavailable.');
  ctx.fillStyle='#fff';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.drawImage(image,0,0,canvas.width,canvas.height);
  const blob=await new Promise<Blob>((resolve,reject)=>canvas.toBlob(b=>b?resolve(b):reject(Error('Could not prepare photo.')),'image/jpeg',0.9));
  return new File([blob],file.name.replace(/\.[^.]+$/,'')+'.jpg',{type:'image/jpeg'});
 }catch{throw Error('Cannot read this photo. Try a JPEG or PNG image, or use the camera.')}finally{URL.revokeObjectURL(url)}
}
