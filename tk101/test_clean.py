import lab as l,pilot,os
try:
 l.start();l.build();l.boot()
 os.chdir('check')
 pilot.capture()
 l.key('q')
 print(l.ci('icon2-screen',0)[-220:])
finally:l.stop()
