'use strict';
const fs=require('fs'),engine=require('./engine.js');
try {
 if(!process.argv[2])throw Error('Usage: node source/cli.js model.json [results.json]');
 const m=JSON.parse(fs.readFileSync(process.argv[2],'utf8').replace(/^\uFEFF/,''));
 const result=engine.advModes.includes(m.mode)?engine.solveAdvanced(m):engine.solveUniversal25(m),out=JSON.stringify(result,null,2)+'\n';
 if(process.argv[3])fs.writeFileSync(process.argv[3],out);else process.stdout.write(out);
} catch(err){console.error('MORE error: '+err.message);process.exitCode=1;}
