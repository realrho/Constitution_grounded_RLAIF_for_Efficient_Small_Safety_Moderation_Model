/** Build the editable Korean RRD handoff deck with the bundled Artifact Tool.
 * Copy this file into a private build directory with its node_modules junction.
 * Required environment: WORKSPACE_DIR, SKILL_DIR, RUNTIME_PYTHON, RUNTIME_NODE_MODULES.
 * Exports a validated PPTX and private slide PNGs; errors are propagated.
 */
import fs from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { Presentation, PresentationFile, FileBlob } from '@oai/artifact-tool';

const root = process.env.WORKSPACE_DIR;
const skill = process.env.SKILL_DIR;
const python = process.env.RUNTIME_PYTHON;
if (!root || !skill || !python) throw new Error('Set WORKSPACE_DIR, SKILL_DIR and RUNTIME_PYTHON');
const build = path.join(root, 'tmp/rrd_deck');
const output = process.env.FINAL_PPTX ?? path.join(root, 'output/pptx/rrd_team_guide_2026-10-06.pptx');
const content = JSON.parse(await fs.readFile(path.join(root, 'docs/rrd_slides.json'), 'utf8'));
const font = 'Malgun Gothic';
const presentation = Presentation.create({ slideSize: { width: 1280, height: 720 } });
const colors = { ink: '#172B3A', muted: '#526575', teal: '#006A70', paper: '#F7F6F2', white: '#FFFFFF' };

/** Add one editable text block. Arguments are slide, content and CSS-pixel bounds.
 * Returns the native shape; overflow is checked during finalization/render review.
 */
function text(slide, value, x, y, width, height, size=32, color=colors.ink, bold=false) {
  const shape = slide.shapes.add({ geometry:'textbox', position:{left:x,top:y,width,height},
    fill:'none', line:{fill:'none',width:0} });
  shape.text = value;
  shape.text.style = { typeface:font, fontSize:size, color, bold, autoFit:'none' };
  return shape;
}

/** Add an editable table using supplied rows; return its native table object.
 * Rows remain evidence rather than rasterized slide artwork.
 */
function table(slide, rows) {
  const count = rows[0].length;
  const widths = count===2 ? [440,696] : count===3 ? [380,350,406] : [340,265,265,266];
  const result = slide.tables.add({ rows:rows.length,columns:count,left:72,top:160,
    width:1136,height:rows.length*70,columnWidths:widths,values:rows });
  result.borders.assign({fill:'#D4DBDC',width:1,style:'solid'});
  for(let r=0;r<rows.length;r++) {
    result.rows[r].height=70;
    for(let c=0;c<count;c++) {
      const cell=result.getCell(r,c);
      cell.fill=r===0?colors.ink:(r%2===0?'#EEF1EF':colors.white);
      cell.text.style={typeface:font,fontSize:25,color:r===0?colors.white:colors.ink,
        bold:r===0,autoFit:'none'};
    }
  }
  return result;
}

const tableSlides=[];
for(let i=0;i<content.slides.length;i++) {
  const spec=content.slides[i];
  const slide=presentation.slides.add();
  slide.background.fill=i===0?colors.ink:colors.paper;
  if(i===0) {
    text(slide,spec.title,78,162,1100,210,66,colors.white,true);
    text(slide,spec.body.join('\n'),82,450,1100,110,28,'#C3DAD8');
  } else {
    text(slide,spec.title,72,42,1136,102,44,colors.ink,true);
    if(spec.table) {
      table(slide,spec.table);
      tableSlides.push(i+1);
      if(spec.body.length) text(slide,spec.body.join('\n'),72,590,1136,70,28,colors.teal);
    } else {
      spec.body.forEach((item,j)=>text(slide,item,78,190+j*138,1124,108,35,j===0?colors.teal:colors.ink));
    }
    text(slide,String(i+1).padStart(2,'0'),1164,672,46,28,18,colors.muted);
  }
  slide.speakerNotes.textFrame.setText(spec.notes);
}
await fs.mkdir(build,{recursive:true});
await fs.mkdir(path.dirname(output),{recursive:true});
const candidate=path.join(build,'candidate.pptx');
await (await PresentationFile.exportPptx(presentation)).save(candidate);
const {finalizePresentation}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
const receipt=await finalizePresentation({workspaceDir:root,candidatePath:candidate,finalPath:output,
  pythonExecutable:python,
  integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),
  layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit',
    ...tableSlides.flatMap(number=>['--require-native-table-slide',String(number)])],
  explicitTotalSlideCount:content.slides.length,requiredNativeTableOwnerSlides:tableSlides,
  fontPolicy:{basis:'design',families:[font]},verifyArtifactToolImport:true,
  receiptPath:path.join(build,'validation.json')});
console.log(JSON.stringify({output,slides:content.slides.length,sha256:receipt.finalSha256}));
const finalDeck=await PresentationFile.importPptx(await FileBlob.load(output));
for(let i=0;i<content.slides.length;i++) {
  const slide=finalDeck.slides.items[i];
  const png=await finalDeck.export({slide,format:'png',scale:1});
  await fs.writeFile(path.join(build,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));
}
console.log('Rendered every final slide');
