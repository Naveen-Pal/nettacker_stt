import subprocess
import csv
import re

KEYWORDS = ['fix', 'repair', 'patch', 'bug', 'resolve', 'correct', 'error', 'issue']
CSV_FILE = 'fixes.csv'

def get_git_log():
    cmd = [
        'git', 'log', '--pretty=format:%H|%P|%s|%m', '--name-only'
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.stdout

def parse_commits(log):
    commits = []
    lines = log.split('\n')
    i = 0
    while i < len(lines):
        if '|' in lines[i]:
            parts = lines[i].split('|')
            commit_hash = parts[0]
            parent_hashes = parts[1]
            message = parts[2]
            is_merge = 'Yes' if parts[3] == 'merge' else 'No'
            files = []
            i += 1
            while i < len(lines) and lines[i] and '|' not in lines[i]:
                files.append(lines[i])
                i += 1
            commits.append({
                'Hash': commit_hash,
                'Message': message,
                'Hashes of parents': parent_hashes,
                'Is a merge commit': is_merge,
                'List of modified files': files
            })
        else:
            i += 1
    return commits

def filter_commits(commits, keywords):
    pattern = re.compile(r'(' + '|'.join(keywords) + r')', re.IGNORECASE)
    return [c for c in commits if pattern.search(c['Message'])]

def write_csv(commits, filename):
    with open(filename, 'w', newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['Hash', 'Message', 'Hashes of parents', 'Is a merge commit', 'List of modified files'])
        for c in commits:
            writer.writerow([
                c['Hash'],
                c['Message'],
                c['Hashes of parents'],
                c['Is a merge commit'],
                str(c['List of modified files'])
            ])

if __name__ == '__main__':
    log = get_git_log()
    commits = parse_commits(log)
    filtered = filter_commits(commits, KEYWORDS)
    write_csv(filtered, CSV_FILE)
    print(f"Saved {len(filtered)} commits to {CSV_FILE}")