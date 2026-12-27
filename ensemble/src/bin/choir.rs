// Drive the original ICON speech device directly. No board, ROM or guest required.
use icon_core::devices::tms5220::Tms5220;
use std::io::{self, Read, Write};

fn main() {
    let mut bytes = Vec::new();
    io::stdin().read_to_end(&mut bytes).unwrap();
    let mut chip = Tms5220::default();
    chip.write(0x60);
    let mut pos = 0;
    let mut pcm = Vec::new();
    loop {
        while pos < bytes.len() && chip.read_status() & 0x40 != 0 {
            chip.write(bytes[pos]);
            pos += 1;
        }
        if chip.read_status() & 0x80 == 0 {
            break;
        }
        assert!(pcm.len() < 8000 * 2 * 170, "speech timeout");
        pcm.extend(chip.sample().to_le_bytes());
    }
    assert_eq!(pos, bytes.len(), "premature stop");
    io::stdout().write_all(&pcm).unwrap();
}
