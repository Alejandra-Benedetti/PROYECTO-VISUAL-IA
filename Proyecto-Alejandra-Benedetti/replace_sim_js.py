html_path = r"c:\Users\aaron\Downloads\Proyecto-Alejandra-Benedetti\Proyecto-Alejandra-Benedetti\app\templates\index.html"
js_path = r"C:\Users\aaron\Downloads\Proyecto-Alejandra-Benedetti\simulator_js.js"

with open(html_path, 'r', encoding='utf-8') as f:
    content = f.read()

with open(js_path, 'r', encoding='utf-8') as f:
    new_js = f.read()

# Find old JS boundaries
old_start = content.find('    let simState = {')
old_end = content.find('</script>', old_start) + len('</script>')

if old_start == -1 or old_end == -1:
    print("Could not find old JS boundaries")
    exit(1)

# Replace
new_content = content[:old_start] + new_js + '\n</script>' + content[old_end:]

with open(html_path, 'w', encoding='utf-8') as f:
    f.write(new_content)

print(f"Replaced simulator JS")
print(f"Old: {old_start} to {old_end}")
print(f"New content length: {len(new_content)}")
