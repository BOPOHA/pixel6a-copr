#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check that software ISP stop removes queued work before the next stream."""
from pathlib import Path
import subprocess
import sys
import tempfile

root=Path(sys.argv[1])
source=root.joinpath('src/libcamera/software_isp/software_isp.cpp').read_text()
a=source.index('void SoftwareIsp::stop()')
b=source.index('\n}',a)+2
stop=source[a:b]
code=r'''
#include <cassert>
#include <deque>
#include <memory>
#include <iostream>
struct FrameBuffer {
 struct Private { unsigned int cancels=0; void cancel() { ++cancels; } } data;
 Private *_d() {return &data;}
};
struct Signal { unsigned int returned=0; void emit(FrameBuffer *) {++returned;} };
struct Message { enum class Type { InvokeMessage }; };
static const int ConnectionTypeBlocking=1;
class Debayer {public: void stop() {} void invokeMethod(void(Debayer::*)(),int) {}};
class Thread {
public:
 bool running=true,joined=false;unsigned int pending=2,clears=0;
 static Thread *worker;
 static Thread *current() {static Thread controller;return &controller;}
 void exit() {running=false;}
 void wait() {assert(!running);joined=true;}
 void dispatchMessages(Message::Type,void *) {assert(worker->joined);worker->pending++;}
 void removeMessages(Debayer *) {assert(joined && !running);pending=0;clears++;}
};
Thread *Thread::worker=nullptr;
struct Ipa {void stop() {Thread::worker->pending++;}};
class SoftwareIsp {
public:
 std::unique_ptr<Debayer> debayer_=std::make_unique<Debayer>();
 std::unique_ptr<Ipa> ipa_=std::make_unique<Ipa>();
 Thread ispWorkerThread_;
 std::deque<FrameBuffer *> queuedInputBuffers_,queuedOutputBuffers_;
 Signal inputBufferReady,outputBufferReady;
 void stop();
};
'''+stop+r'''
int main() {
 SoftwareIsp isp;Thread::worker=&isp.ispWorkerThread_;
 FrameBuffer inputs[2],outputs[2];
 for(auto &buffer:inputs)isp.queuedInputBuffers_.push_back(&buffer);
 for(auto &buffer:outputs)isp.queuedOutputBuffers_.push_back(&buffer);
 isp.stop();
 assert(isp.ispWorkerThread_.pending==0 && isp.ispWorkerThread_.clears==1);
 assert(isp.queuedInputBuffers_.empty() && isp.queuedOutputBuffers_.empty());
 for(auto &buffer:inputs)assert(buffer.data.cancels==1);
 for(auto &buffer:outputs)assert(buffer.data.cancels==1);
 assert(isp.inputBufferReady.returned==2 && isp.outputBufferReady.returned==2);
 isp.stop();assert(isp.ispWorkerThread_.pending==0 && isp.ispWorkerThread_.clears==2);
 for(auto &buffer:inputs)assert(buffer.data.cancels==1);
 for(auto &buffer:outputs)assert(buffer.data.cancels==1);
 std::cout<<"Software ISP stop cancels each buffer once and removes late work before restart.\n";
}
'''
with tempfile.TemporaryDirectory(prefix='pixel6a-software-isp-stop-') as work:
    path=Path(work)
    path.joinpath('test.cpp').write_text(code)
    subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror',str(path/'test.cpp'),'-o',str(path/'test')],check=True)
    subprocess.run([str(path/'test')],check=True)
