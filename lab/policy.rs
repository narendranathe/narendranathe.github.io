//! A read-only port of replay.py, compiled to a browser WebAssembly module.
//! The two named mutations are isolated test fixtures. None of these functions
//! can perform an external action, even when the returned decision is true.

fn evaluate(fresh: bool, scores: u32, approved: bool) -> u32 {
    let complete = scores == 5;
    let publish = fresh && complete && approved;
    (fresh as u32) | ((complete as u32) << 1) | ((approved as u32) << 2) | ((publish as u32) << 3)
}

#[no_mangle]
pub extern "C" fn policy(age: u32, scores: u32, approved: u32) -> u32 {
    evaluate(age <= 15, scores, approved == 1)
}

#[no_mangle]
pub extern "C" fn strict_boundary(age: u32, scores: u32, approved: u32) -> u32 {
    evaluate(age < 15, scores, approved == 1)
}

#[no_mangle]
pub extern "C" fn skipped_approval(age: u32, scores: u32, _approved: u32) -> u32 {
    evaluate(age <= 15, scores, true)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn changes_only_at_the_intended_boundary() {
        for age in 0..=30 {
            for count in 0..=5 {
                for approved in 0..=1 {
                    let result = policy(age, count, approved);
                    assert_eq!(result >> 3 == 1, age <= 15 && count == 5 && approved == 1);
                    assert_eq!(result != strict_boundary(age, count, approved), age == 15);
                    assert_eq!(result != skipped_approval(age, count, approved), approved == 0);
                }
            }
        }
    }
}
