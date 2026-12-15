import asyncio, json, sys, edge_tts, os
spec=json.load(open(sys.argv[1],encoding='utf-8')); out=sys.argv[2]; rate=sys.argv[3] if len(sys.argv)>3 else "+4%"
async def one(l):
    c=edge_tts.Communicate(l['say'],spec['voice'],rate=rate,pitch="-2Hz",boundary="WordBoundary")
    words=[]; audio=bytearray()
    async for ch in c.stream():
        if ch['type']=='audio': audio+=ch['data']
        elif ch['type'] in('WordBoundary','SentenceBoundary'):
            words.append({'t':ch['offset']/1e7,'d':ch['duration']/1e7,'w':ch['text']})
    open(f"{out}/{l['id']}.mp3",'wb').write(audio)
    json.dump(words,open(f"{out}/{l['id']}.words.json",'w',encoding='utf-8'),ensure_ascii=False)
async def main():
    for l in spec['lines']: await one(l)
asyncio.run(main())
