export const meta = {
  name: 'step3-blind-readers',
  description: 'Two independent blind readers grade each pack of the Step 3 evaluation',
  phases: [{ title: 'Grade', detail: 'two fresh readers per pack, each writes its own grades file' }],
}

const DIR = args.dir
const PACKS = args.packs
const READERS = ['r1', 'r2']
const SCHEMA = {
  type: 'object',
  properties: {
    file: { type: 'string', description: 'absolute path of the grades file written' },
    codes: { type: 'number', description: 'how many codes the file grades' },
    hard_calls: { type: 'string', description: 'one line on anything that was hard to judge, or empty' },
  },
  required: ['file', 'codes'],
}

phase('Grade')
const jobs = []
for (const pack of PACKS) for (const reader of READERS) jobs.push({ pack, reader })

const results = await parallel(jobs.map((job) => () => agent(
  [
    `You are a careful, independent reader grading texts blind for an evaluation.`,
    ``,
    `Your pack is the file ${DIR}\\grading\\${job.pack}.md . Read ALL of it before grading (it can be long: read it in parts with offset and limit until you reach the end). The pack itself says what the request was, what the documents say, what to judge and the exact JSON to hand back. Follow it exactly.`,
    ``,
    `Rules:`,
    `- Judge only from the pack. Do not open, list or search any other file or folder of the repository (no other packs, no runs, no keys, no grades of others, no code). The texts are named only by codes on purpose.`,
    `- Grade every code in the pack, each on its own, by reading it. Many texts are similar or identical: still read and grade each one. Do not write code or scripts to grade.`,
    `- Write your grades as one JSON file at exactly this path: ${DIR}\\grades\\${job.pack}.${job.reader}.json (create the grades folder if it is missing). Use exactly the shape the pack gives, with every code under "outputs".`,
    `- After writing, read the file back once to check it is valid JSON and holds every code of the pack. Fix it if not.`,
    ``,
    `Return the path of the file you wrote, how many codes it grades, and one line on anything hard to judge.`,
  ].join('\n'),
  { label: `${job.pack}:${job.reader}`, phase: 'Grade', schema: SCHEMA },
).then((r) => ({ ...job, ...(r || {}) }))))

return results
