-- Resolve the generated page fragment after the project's pre-render hook.
function Div(block)
  if block.identifier == "notebook-library" then
    local file = assert(io.open("web/_library.html", "r"))
    local html = file:read("*a")
    file:close()
    return pandoc.RawBlock("html", html)
  end
end
