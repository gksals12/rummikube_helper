const fs=require('node:fs')
const {Resvg}=require('./build/icon-tools/node_modules/@resvg/resvg-js')
const svg=fs.readFileSync('hansu.svg')
const sizes=[16,20,24,32,40,48,64,96,128,256]
const header=Buffer.alloc(6+sizes.length*16)
header.writeUInt16LE(1,2)
header.writeUInt16LE(sizes.length,4)
let offset=header.length
const images=sizes.map((size,i)=>{
  const data=new Resvg(svg,{fitTo:{mode:'width',value:size}}).render().asPng()
  let pos=6+16*i
  header[pos]=header[pos+1]=size%256
  header.writeUInt16LE(1,pos+4)
  header.writeUInt16LE(32,pos+6)
  header.writeUInt32LE(data.length,pos+8)
  header.writeUInt32LE(offset,pos+12)
  offset+=data.length
  if(size===128)fs.writeFileSync('build/icon-preview.png',data)
  return data
})
fs.writeFileSync('hansu.ico',Buffer.concat([header,...images]))

