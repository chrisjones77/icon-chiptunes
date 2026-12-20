// The SSW 4.10.05 ICON2 console uses a font screen_text() may not decode.
// Match the visible 8x10 prompt cells, including a blank and the block cursor.
// No console images, credential characters or guest font files are logged.
use super::{idle, ws, Rig};
const SPACE: u32 = 0x404ba46d;
const CURSOR: u32 = 0x98b90efb;
pub const LOGIN: &[u32] = &[
    0x781a408b, 0x8b4e9867, 0xfbd629cb, 0xabebb60d, 0x7e053e0b, 0x306b9e7d, SPACE, CURSOR,
];
pub const PASSWORD: &[u32] = &[
    0xc25f9067, 0x672c846b, 0x212cdea1, 0x212cdea1, 0x58685be1, 0x8b4e9867, 0x2a3cbdab, 0x6e7f1e27,
    0x306b9e7d, SPACE, CURSOR,
];
pub const SHELL: &[u32] = &[0xba06a379, SPACE, CURSOR];

fn matches(fb: &[u8], prompt: &[u32]) -> bool {
    let Some(row) = fb
        .chunks_exact(800)
        .rev()
        .find(|row| row.iter().any(|&v| v != 0))
    else {
        return false;
    };
    (0..80).all(|x| {
        let hash = (0..10).fold(2166136261u32, |v, i| {
            (v ^ row[80 * i + x] as u32).wrapping_mul(16777619)
        });
        hash == prompt.get(x).copied().unwrap_or(SPACE)
    })
}
pub(super) fn ready(r: &mut Rig, k: usize, prompt: &[u32]) -> bool {
    let w = ws(r, k);
    if w.ports.get(&0xf700).map(|v| v & 0x27) != Some(0x20) {
        return false;
    }
    let (Some(&lo), Some(&hi)) = (w.ports.get(&0xf708), w.ports.get(&0xf709)) else {
        return false;
    };
    let start = (u16::from_le_bytes([lo, hi]) as usize + 2) * 16;
    w.ram
        .get(start..start + 19200)
        .is_some_and(|fb| matches(fb, prompt))
}
fn barrier(r: &mut Rig, count: usize, prompt: &[u32], seconds: usize) -> Result<(), usize> {
    for i in 0..=seconds {
        if let Some(k) = (0..count).find(|&k| !ready(r, k, prompt)) {
            if i == seconds {
                return Err(k);
            }
            idle(r, 1.);
        } else {
            return Ok(());
        }
    }
    unreachable!()
}
pub fn wait(r: &mut Rig, count: usize, prompt: &[u32]) {
    if let Err(k) = barrier(r, count, prompt, 60) {
        panic!("console prompt timeout at workstation index {k}, stopping before further input")
    }
}
pub fn send(r: &mut Rig, count: usize, prompt: &[u32], line: &str) {
    assert!(!line.chars().any(char::is_control));
    wait(r, count, prompt);
    for k in 0..count {
        ws(r, k).type_text(&format!("{line}\r"));
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use icon_core::icon2::{rom_with_nvram, workstation_nvram, Icon2, Variant};
    use std::{env, fs};
    #[test]
    #[ignore = "requires private ROM and disposable QNX boot image"]
    fn delayed_station() {
        let mut r = Rig::new(&fs::read(env::var("ROM").unwrap()).unwrap(), 0).unwrap();
        r.ram_kb = 1024;
        r.power_on_fileserver(Some(fs::read(env::var("TEST_IMG").unwrap()).unwrap()), None)
            .unwrap();
        r.wait_login(0).unwrap();
        for k in 0..2 {
            r.lan.power_on_icon2(
                k,
                Icon2::new(rom_with_nvram(workstation_nvram(
                    24 + k as u8,
                    1,
                    Variant::Video,
                ))),
            );
            idle(&mut r, 20.);
        }
        wait(&mut r, 2, LOGIN);
        ws(&mut r, 0).type_text("dummy\r");
        wait(&mut r, 1, PASSWORD);
        assert_eq!(barrier(&mut r, 2, PASSWORD, 2), Err(1));
        assert!(ready(&mut r, 1, LOGIN));
        ws(&mut r, 1).type_text("dummy\r");
        wait(&mut r, 2, PASSWORD);
    }
}
