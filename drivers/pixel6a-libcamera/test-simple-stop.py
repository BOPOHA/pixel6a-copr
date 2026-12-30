#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check that simple camera shutdown cancels all tracked requests once."""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')
source = root.joinpath('src/libcamera/pipeline/simple/simple.cpp').read_text()
a = source.index('struct SimpleFrameInfo {')
b = source.index('struct SimplePipelineInfo {', a)
frames = source[a:b]
a = source.index('void SimpleCameraData::clearIncompleteRequests()')
b = source.index('\n}', a) + 2
cleanup = source[a:b]
code = r'''
#include <cassert>
#include <cstdint>
#include <map>
#include <queue>
#include <vector>
#include <iostream>
#define ASSERT(value) assert(value)
struct Request {
 uint32_t number;unsigned int cancels=0;bool returned=false;
 uint32_t sequence() const {return number;}
};
''' + frames + r'''
struct SimpleCameraData;
class SimplePipelineHandler {
public:
 SimpleCameraData *data=nullptr;std::queue<Request *> queued;
 void cancelRequest(Request *request);
};
struct SimpleCameraData {
 struct RequestOutputs {Request *request;};
 std::queue<RequestOutputs> conversionQueue_;
 SimpleFrames frameInfo_;
 SimplePipelineHandler handler;
 SimpleCameraData() {handler.data=this;}
 SimplePipelineHandler *pipe() {return &handler;}
 void clearIncompleteRequests();
};
void SimplePipelineHandler::cancelRequest(Request *request) {
 assert(data->frameInfo_.find(request->sequence())==nullptr);
 assert(data->conversionQueue_.empty());
 assert(!request->returned && request->cancels==0);request->cancels++;
 while(!queued.empty() && queued.front()->cancels) {
  queued.front()->returned=true;queued.pop();
 }
}
''' + cleanup + r'''
static void track(SimpleCameraData &data,Request &request,bool conversion) {
 data.frameInfo_.create(&request,true);data.handler.queued.push(&request);
 if(conversion)data.conversionQueue_.push({&request});
}
int main() {
 {SimpleCameraData data;data.clearIncompleteRequests();assert(data.handler.queued.empty());}
 {SimpleCameraData data;Request request{1};track(data,request,false);
 data.clearIncompleteRequests();assert(request.cancels==1 && request.returned);
 data.clearIncompleteRequests();assert(request.cancels==1);}
 {SimpleCameraData data;Request requests[]={{1},{2},{3},{4}};
 for(unsigned int i=0;i<4;i++)track(data,requests[i],i>=2);
 data.clearIncompleteRequests();assert(data.handler.queued.empty());
 for(auto &request:requests)assert(request.cancels==1 && request.returned);}
 {SimpleCameraData data;Request done{1},pending{2};
 data.frameInfo_.create(&done,false);data.frameInfo_.destroy(1);
 track(data,pending,false);data.clearIncompleteRequests();
 assert(done.cancels==0 && pending.cancels==1);}
 {SimpleCameraData data;Request wrapped[]={{UINT32_MAX},{0}};
 for(auto &request:wrapped)track(data,request,true);
 data.clearIncompleteRequests();assert(data.handler.queued.empty());
 for(auto &request:wrapped)assert(request.cancels==1 && request.returned);}
 std::cout << "Simple camera shutdown: idle, metadata wait, mixed queues, completion, wrap, and repeat pass.\n";
}
'''
with tempfile.TemporaryDirectory(prefix='pixel6a-simple-stop-') as work:
    path = Path(work)
    path.joinpath('test.cpp').write_text(code)
    subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror',str(path/'test.cpp'),'-o',str(path/'test')],check=True)
    subprocess.run([str(path/'test')],check=True)
