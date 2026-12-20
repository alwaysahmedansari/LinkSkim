#!/usr/bin/env python3
from build_app import generate, FILES
import pathlib
import tempfile
import subprocess
import unittest
import shutil
import xml.etree.ElementTree as ET

A = "{http://schemas.android.com/apk/res/android}"
T = "{http://schemas.android.com/tools}"
JAVA = pathlib.Path("app/src/main/java/com/linkskim/app")
HARNESS = r'''
import com.linkskim.app.Links;
import com.linkskim.app.Diagnostics;
import com.linkskim.app.Diagnostics.Stage;
import com.linkskim.app.MediaChecks;
import java.io.*;
import java.nio.file.*;
public class LinkChecks {
    static int count;
    static void check(boolean ok) { if(!ok) throw new AssertionError("Check "+count); count++; }
    static void bad(String s) { try { Links.parse(s); throw new AssertionError("Accepted "+s); } catch (IllegalArgumentException e) { count++; } }
    static void rejected(File file) throws Exception { try { MediaChecks.verifyMp4(file); throw new AssertionError("Accepted invalid file"); } catch(IOException expected) { count++; } }
    public static void main(String[] args) throws Exception {
        Links.Link reel=Links.parse("  https://www.instagram.com/reel/ABcd_123/?igsh=abc  ");
        check(reel.kind==Links.Kind.REEL);
        check(reel.url.equals("https://www.instagram.com/reel/ABcd_123/"));
        check(Links.parse("https://m.instagram.com/reel/ABCD").url.equals("https://www.instagram.com/reel/ABCD/"));
        Links.Link direct=Links.parse("https://media.example.org/test.MP4?token=example");
        check(direct.kind==Links.Kind.MP4);
        check(direct.url.endsWith("?token=example"));
        bad(null); bad(""); bad("http://example.org/video.mp4");
        bad("https://example.org@www.instagram.com/reel/Abcd/");
        bad("https://www.instagram.com.evil.test/reel/Abcd/");
        bad("https://www.instagram.com/stories/example/123/");
        bad("https://www.instagram.com/p/ABCD/");
        bad("https://www.instagram.com/reel/../../video.mp4");
        bad("https://www.instagram.com/reel/ABCD/#frag");
        bad("https://www.instagram.com/reel/ABC%20D/");
        bad("https://www.instagram.com/reel/ABCD/ https://example.org/v.mp4");
        bad("--exec rm");
        bad("file:///tmp/video.mp4");
        bad("https://127.0.0.1/video.mp4");
        bad("https://localhost/video.mp4");
        bad("https://media.example.org:8080/video.mp4");
        bad("https://media.example.org/video.html");
        bad("https://www.instagram.com/reel/AB/");
        check(Links.MAX_BYTES==262144000L);
        String secret=" https://user:pass@media.example/x.mp4?token=SECRET Cookie: session=SECRET\nBearer SECRET";
        String[][] cases={{"HTTP Error 429","RATE_LIMIT"},{"HTTP 403","DENIED"},{"HTTP 404","UNAVAILABLE"},{"Login required","RESTRICTED"},{"Requested format is not available","FORMAT"},{"Unable to extract data","EXTRACTOR"},{"timed out","TIMEOUT"},{"No space left","STORAGE"},{"unknown","UNKNOWN"}};
        for(String[] c:cases){
            Throwable cause=new IOException(c[0]+secret);
            Diagnostics.record(reel.kind,Stage.REEL,new IOException(secret,cause));
            check(Diagnostics.report().endsWith("Result: "+c[1]));
            check(!Diagnostics.report().matches("(?s).*(SECRET|https|user:pass|Cookie|Bearer|ABcd_123).*"));
        }
        Diagnostics.record(direct.kind,Stage.DIRECT,new java.net.UnknownHostException(secret));
        check(Diagnostics.report().endsWith("Result: DNS"));
        check(Diagnostics.report().contains("2025.11.12"));
        Diagnostics.record(direct.kind,Stage.SAVED,null);
        check(Diagnostics.report().endsWith("Result: SAVED"));
        Path p=Path.of(args[0]);
        Files.write(p,new byte[]{0,0,0,16,102,116,121,112,105,115,111,109,0,0,0,0});
        MediaChecks.verifyMp4(p.toFile()); count++;
        Files.writeString(p,"<html>not video</html>"); rejected(p.toFile());
        Files.write(p,new byte[]{1,2}); rejected(p.toFile());
        Files.delete(p); rejected(p.toFile());
        System.out.println("Java URL/file checks: "+count+" passed");
    }
}
'''
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.base=pathlib.Path(t.name); self.root=self.base/"app"
        self.assertEqual(generate(self.root),len(FILES))
    def test_generate(self):
        self.assertEqual(len(FILES),17)
        self.assertEqual(len(list(p for p in self.root.rglob("*") if p.is_file())),17)
        for name,data in FILES.items(): self.assertEqual((self.root/name).read_text(),data)
    def test_repeat(self):
        other=self.base/"other"; generate(other)
        for name in FILES: self.assertEqual((self.root/name).read_bytes(),(other/name).read_bytes())
        with self.assertRaises(ValueError): generate(self.root)
    def test_xml_permissions(self):
        m=ET.parse(self.root/"app/src/main/AndroidManifest.xml").getroot()
        actual={p.attrib[A+"name"] for p in m.findall("uses-permission") if p.attrib.get(T+"node")!="remove"}
        self.assertEqual(actual,{"android.permission.INTERNET","android.permission.SYSTEM_ALERT_WINDOW",
            "android.permission.FOREGROUND_SERVICE","android.permission.FOREGROUND_SERVICE_SPECIAL_USE","android.permission.POST_NOTIFICATIONS"})
        service=m.find("application/service")
        self.assertEqual(service.attrib[A+"exported"],"false")
        self.assertEqual(service.attrib[A+"foregroundServiceType"],"specialUse")
        self.assertEqual(m.find("application").attrib[A+"usesCleartextTraffic"],"false")
        for file in self.root.rglob("*.xml"): ET.parse(file)
    def test_user_visible_overlay(self):
        s=(self.root/JAVA/"OverlayService.java").read_text()
        for token in ("Settings.canDrawOverlays", "TYPE_APPLICATION_OVERLAY","START_NOT_STICKY","removeViewImmediate","setExpanded","Paste", "pendingLink", "SERVICE_TYPE_SPECIAL_USE", "Close bar"):
            self.assertIn(token,s)
        self.assertLess(s.index("startForeground(NOTIFICATION"),s.index("wm.addView(panel"))
        self.assertEqual(s.count("getPrimaryClip()"),1)
        for token in ("AccessibilityService", "addPrimaryClipChangedListener", "createVirtualDisplay", "FLAG_SECURE", "BOOT_COMPLETED"):
            self.assertNotIn(token,s)
    def test_downloader_boundaries(self):
        d=(self.root/JAVA/"Downloader.java").read_text()
        for token in ("YoutubeDLRequest", "--ignore-config", "--no-playlist", "--age-limit", "--fixup", "protocol=https", "getResponseCode", "IS_PENDING", "Video.Media.EXTERNAL_CONTENT_URI", "MediaChecks.verifyMp4", "validateVideo", "destroyProcessById"):
            self.assertIn(token,d)
        for token in ("--cookies", "--username", "--password", "--no-check-certificates", "--geo-bypass", "--recode-video", "MediaRecorder", "Runtime.getRuntime().exec"):
            self.assertNotIn(token,d)
        gradle=(self.root/"app/build.gradle").read_text()
        self.assertIn("library:0.18.1",gradle)
        self.assertIn("arm64-v8a",gradle)
        self.assertNotIn(":ffmpeg:",gradle)
    def test_java_validation(self):
        harness=self.base/"LinkChecks.java"; harness.write_text(HARNESS)
        classes=self.base/"classes"; classes.mkdir()
        compiler=["javac"] if shutil.which("javac") else ["java","-m","jdk.compiler/com.sun.tools.javac.Main"]
        subprocess.run(compiler+["-d",str(classes),str(self.root/JAVA/"Links.java"),str(self.root/JAVA/"MediaChecks.java"),str(self.root/JAVA/"Diagnostics.java"),str(harness)],check=True)
        subprocess.run(["java","-cp",str(classes),"LinkChecks",str(self.base/"sample.mp4")],check=True)
    def test_license(self):
        self.assertIn("GNU GENERAL PUBLIC LICENSE",(self.root/"LICENSE").read_text())
        self.assertEqual((self.root/"LICENSE").read_bytes(),(self.root/"app/src/main/assets/GPL-3.txt").read_bytes())
        self.assertIn("0.18.1",(self.root/"THIRD_PARTY.md").read_text())

if __name__=="__main__": unittest.main(verbosity=2)
