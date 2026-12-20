// Local recorder. One LEXICON, ten independent network-booted ICON2 boards.
use icon_core::{
    icon2::{rom_with_nvram, workstation_nvram, Board, Icon2, Variant},
    machine::CPU_HZ,
    session::Rig,
};
use std::{
    env, fs,
    io::{BufWriter, Write},
    process::{Command, Stdio},
};
const N: usize = 10;
const IDS: [usize; N] = [24, 16, 17, 18, 19, 20, 21, 22, 23, 25];
fn ws(r: &mut Rig, k: usize) -> &mut Board {
    &mut r.lan.icon2[k].as_mut().unwrap().board
}
fn port(r: &mut Rig, k: usize, p: u16) -> u8 {
    ws(r, k).ports.get(&p).copied().unwrap_or(0)
}
fn mode(r: &mut Rig, k: usize) -> u8 {
    port(r, k, 0xf700) & 7
}
fn idle(r: &mut Rig, t: f64) {
    r.lan.run((CPU_HZ as f64 * t) as u64);
}
fn broadcast(r: &mut Rig, s: &str) {
    for k in 0..N {
        ws(r, k).type_text(s);
    }
}
fn show(r: &mut Rig) {
    for k in 0..N {
        if mode(r, k) != 5 {
            println!(
                "{} {:?}",
                IDS[k],
                ws(r, k)
                    .screen_text()
                    .trim()
                    .lines()
                    .rev()
                    .take(4)
                    .collect::<Vec<_>>()
            );
        }
    }
}
fn main() {
    let args: Vec<_> = env::args().collect();
    let mut r = Rig::new(&fs::read(&args[1]).unwrap(), 0).unwrap();
    r.ram_kb = 1024;
    let out = "build/capture";
    fs::create_dir_all(out).unwrap();
    r.power_on_fileserver(Some(fs::read(&args[2]).unwrap()), None)
        .unwrap();
    r.wait_login(0).unwrap();
    let user = env::var("QNX_USER").unwrap();
    let pass = env::var("QNX_PASS").unwrap();
    r.login(0, &user, &pass).unwrap();
    println!("LEXICON ready");
    for k in 0..N {
        r.lan.power_on_icon2(
            k,
            Icon2::new(rom_with_nvram(workstation_nvram(
                IDS[k] as u8,
                1,
                Variant::Video,
            ))),
        );
        idle(&mut r, 18.);
    }
    for i in 0..2 {
        idle(&mut r, 10.);
        println!("boot {}", i * 10 + 10);
        if (0..N).all(|k| ws(&mut r, k).screen_text().contains("Login:")) {
            break;
        }
    }
    for k in 0..N {
        fs::write(format!("build/boot{k}.rgba"), ws(&mut r, k).render_rgba()).unwrap();
    }
    println!("booted {}", r.seconds());
    show(&mut r);
    for (cmd, t) in [
        (&user, 8.),
        (&pass, 14.),
        (&String::from("stty -edit -echo"), 3.),
    ] {
        broadcast(&mut r, &format!("{cmd}\r"));
        idle(&mut r, t);
    }
    for k in 0..N {
        ws(&mut r, k).type_text(&format!("/pipe/pipe /pipe/r{} {}\r", IDS[k], k));
        idle(&mut r, 1.);
    }
    for i in 0..90 {
        idle(&mut r, 5.);
        let modes: Vec<_> = (0..N).map(|k| mode(&mut r, k)).collect();
        println!("arm {} {modes:?}", r.seconds());
        if modes == [5; N] {
            break;
        }
        if i % 6 == 5 {
            fs::write("build/state.img", r.hard_disk().unwrap()).unwrap();
        }
    }
    show(&mut r);
    assert!((0..N).all(|k| mode(&mut r, k) == 5));
    idle(&mut r, 3.);
    let mut ff = Command::new("ffmpeg")
        .args([
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgba",
            "-video_size",
            "1280x1200",
            "-framerate",
            "15",
            "-i",
            "-",
            "-vf",
            "scale=640:1200:flags=neighbor",
            "-pix_fmt",
            "yuv444p",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "15",
            &format!("{out}/wall.mp4"),
        ])
        .stdin(Stdio::piped())
        .spawn()
        .unwrap();
    let mut video = BufWriter::new(ff.stdin.take().unwrap());
    let mut stems: Vec<_> = (0..N)
        .map(|k| BufWriter::new(fs::File::create(format!("{out}/{}.f32", IDS[k])).unwrap()))
        .collect();
    for k in 0..N {
        assert_eq!(port(&mut r, k, 0xf7e0) & 1, 0);
        ws(&mut r, k).audio_restart();
    }
    let mut first = [0; N];
    let mut last = [0; N];
    let start = r.seconds();
    // Only the bandleader receives a key. All other starts are guest IPC.
    ws(&mut r, 0).type_text(" ");
    for frame in 0..169 * 15 {
        let end = start + (frame + 1) as f64 / 15.;
        while r.seconds() < end {
            let remain = ((end - r.seconds()) * CPU_HZ as f64).ceil() as u64;
            r.lan.run(remain.clamp(
                1,
                if frame < 30 || frame > 2460 {
                    100
                } else {
                    CPU_HZ as u64 / 500
                },
            ));
            for k in 0..N {
                let ctrl = port(&mut r, k, 0xf7e0);
                if ctrl & 9 == 9 {
                    assert_eq!(ctrl & 16, 0);
                    let us = ((r.seconds() - start) * 1000000.).round() as u64;
                    if first[k] == 0 {
                        first[k] = us;
                    }
                    last[k] = us;
                }
            }
        }
        let mut screens = vec![];
        for k in 0..N {
            if mode(&mut r, k) != 5 && frame < 2475 {
                println!("early exit {} at {}", IDS[k], frame);
            }
            let board = ws(&mut r, k);
            for s in board.take_audio(22050) {
                stems[k].write_all(&s.to_le_bytes()).unwrap();
            }
            screens.push(if mode(&mut r, k) == 5 {
                ws(&mut r, k).render_rgba()
            } else {
                vec![0; 640 * 240 * 4]
            });
        }
        for row in 0..5 {
            for y in 0..240 {
                for k in [row, row + 5] {
                    video
                        .write_all(&screens[k][y * 2560..(y + 1) * 2560])
                        .unwrap();
                }
            }
        }
        if frame % 225 == 0 {
            println!("score {} s, DAC onset {first:?}", frame / 15);
        }
    }
    drop(stems);
    drop(video);
    assert!(ff.wait().unwrap().success());
    println!("DAC us start {first:?} last {last:?}");
    idle(&mut r, 5.);
    fs::write(format!("{out}/results.img"), r.hard_disk().unwrap()).unwrap();
    fs::write(
        format!("{out}/clock.txt"),
        format!("DAC us start {first:?} last {last:?}\n"),
    )
    .unwrap();
    assert!(first.iter().all(|t| *t > 0));
}
