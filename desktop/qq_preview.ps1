param([switch]$Probe,[switch]$NamesOnly,[switch]$Stream)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$tree=[System.Windows.Automation.TreeScope]::Descendants
$any=[System.Windows.Automation.Condition]::TrueCondition
$group=[System.Windows.Automation.PropertyCondition]::new([System.Windows.Automation.AutomationElement]::ControlTypeProperty,[System.Windows.Automation.ControlType]::Group)
$request=[System.Windows.Automation.CacheRequest]::new()
# Cache layout only. Fetch text only after checking the exact conversation name.
$request.Add([System.Windows.Automation.AutomationElement]::ClassNameProperty)
$request.Add([System.Windows.Automation.AutomationElement]::BoundingRectangleProperty)
$request.Add([System.Windows.Automation.AutomationElement]::ControlTypeProperty)
$request.Push()
function Read-Snapshot($targets){
$windows=@(Get-Process QQ -ErrorAction SilentlyContinue | Where-Object MainWindowHandle -ne 0)
if($windows.Count -ne 1){return 'window|'}
$root=[System.Windows.Automation.AutomationElement]::FromHandle($windows[0].MainWindowHandle)
if($root.Current.IsOffscreen){return 'window|'}
$elements=$root.FindAll($tree,$any)
$lists=@($elements | Where-Object {($_.Cached.ClassName -split ' ') -contains 'recent-contact-list'})
if($lists.Count -ne 1){return 'list|'}
$items=@($lists[0].FindAll($tree,$group) | Where-Object {($_.Cached.ClassName -split ' ') -contains 'recent-contact-item'})
$selected=$null;$muted=0;$valid=0;$validMuted=0
foreach($row in $items){
 $box=$row.Cached.BoundingRectangle
 if($box.Height -le 0){continue}
 $nodes=$row.FindAll($tree,$any)
 $mute=@($nodes | Where-Object {($_.Cached.ClassName -split ' ') -contains 'no-disturb-icon'})
 if($mute.Count){$muted++}
 # Only direct text children of item__content belong to a preview.
 # Nested labels include the unread counter. Bounding rectangles of wrapped
 # fragments overlap, so retain provider order instead of sorting by X.
 $content=@($nodes|Where-Object {($_.Cached.ClassName -split ' ') -contains 'item__content'})
 if($content.Count -ne 1){continue}
 $direct=$content[0].FindAll([System.Windows.Automation.TreeScope]::Children,$any)
 $fields=@($direct | Where-Object {$_.Cached.ControlType -eq [System.Windows.Automation.ControlType]::Text})
 $head=@($fields | Where-Object {$b=$_.Cached.BoundingRectangle;($b.Y-$box.Y) -lt $box.Height*.5 -and ($b.X-$box.X) -lt $box.Width*.55} | Sort-Object {$_.Cached.BoundingRectangle.X})
 $body=@($fields | Where-Object {$b=$_.Cached.BoundingRectangle;($b.Y-$box.Y) -ge $box.Height*.5})
 if(!$head.Count){continue}
 $valid++;if($mute.Count){$validMuted++}
 if($Probe){continue}
 $name=$head[0].Current.Name
 if(!$name){continue}
 $key=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($name))
 if($NamesOnly){ Write-Output ("name|"+$key);continue }
 if([array]::IndexOf($targets,$name) -lt 0){continue}
 if(!$body.Count){Write-Output ("row|"+$key+"|||0|");continue}
 if(($row.Cached.ClassName -split ' ') -contains 'recent-contact-item--selected'){
  $selected=$row;$selectedName=$name;$selectedHead=$head[0]
 }
 $clock=@($fields | Where-Object {$b=$_.Cached.BoundingRectangle;($b.Y-$box.Y) -lt $box.Height*.5 -and ($b.X-$box.X) -gt $box.Width*.55})
 $stamp=if($clock.Count){$clock[-1].Current.Name}else{''}
 $mention=0
 $pieces=@($body | ForEach-Object {$_.Current.Name})
 # QQ inserts a separate mention badge just before the sender when unread.
 for($i=1;$i -lt [Math]::Min($pieces.Count-1,6);$i++){
   if($pieces[$i] -match '[:\uFF1A]\s*$' -and (($pieces[0..($i-1)] -join '') -match '^(?:\[@[^\]]+\]|\[\d+\+?\u6761\])+$')){
     if(($pieces[0..($i-1)] -join '') -match '@(?:\u6211|\u5168\u4F53\u6210\u5458)'){$mention=1}
     $pieces=$pieces[$i..($pieces.Count-1)]
     break
   }
 }
 $line=$pieces -join ''
 $lead=''
 if($pieces.Count -ge 2 -and $pieces[0] -match '[:\uFF1A]\s*$'){$lead=$pieces[0]}
 if($pieces.Count -ge 3 -and $pieces[1] -match '^\s*[:\uFF1A]\s*$'){$lead=$pieces[0]+$pieces[1]}
 $prefix=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($lead))
 if($head[0].Current.Name -cne $name){continue}
 $out=@($name,$line.Trim(),$stamp) | ForEach-Object {[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes([string]$_))}
 Write-Output ("row|"+($out -join '|')+'|'+[int]($mute.Count -gt 0)+'|'+$prefix+'|'+$mention)
}
if($Probe){Write-Output "rows=$($items.Count) marked=$validMuted ordinary=$($valid-$validMuted) structured=$valid";exit}
if($selected -and !$NamesOnly){
 try{
  $messages=@($elements | Where-Object {($_.Cached.ClassName -split ' ') -contains 'message-container'} | Select-Object -Last 40)
  $lines=@()
  foreach($container in $messages){
   $children=$container.FindAll([System.Windows.Automation.TreeScope]::Children,$any)
   $bubbles=@($children | Where-Object {($_.Cached.ClassName -split ' ') -contains 'msg-content-container' -and ($_.Cached.ClassName -split ' ') -contains 'container--others'})
   if($bubbles.Count -ne 1){continue}
   $avatar=@($children | Where-Object {($_.Cached.ClassName -split ' ') -contains 'avatar-span'})
   $sender=''
   if($avatar.Count -eq 1){$sender=$avatar[0].Current.Name}
   $parts=@()
   foreach($kid in $bubbles[0].FindAll([System.Windows.Automation.TreeScope]::Children,$any)){
    $classes=$kid.Cached.ClassName -split ' '
    if($classes -contains 'face-element'){$parts+=('[ '+[char]0x8868+[char]0x60c5+']').Replace(' ','');continue}
    if($classes -contains 'reply-element'){continue}
    if($kid.Cached.ControlType -eq [System.Windows.Automation.ControlType]::Text){$parts+=$kid.Current.Name}
    elseif($classes -contains 'text-element--at' -or $classes -contains 'text-link'){
     foreach($e in $kid.FindAll($tree,$any)){if($e.Cached.ControlType -eq [System.Windows.Automation.ControlType]::Text){$parts+=$e.Current.Name}}
    }
   }
   $text=($parts -join '').Trim()
   if($text){
    $id=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes([string]$sender))
    $lines+=($id+':'+[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($text)))
   }
  }
  if($lines.Count -and ($selected.Current.ClassName -split ' ') -contains 'recent-contact-item--selected' -and $selectedHead.Current.Name -ceq $selectedName){
   $key=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($selectedName))
   Write-Output ("bubble|"+$key+"|"+($lines -join '|'))
  }
 }catch{}
}
}
do {
 $targets=@()
 if(!$Probe -and !$NamesOnly){
    $encoded=[Console]::In.ReadLine()
    if(!$encoded){break}
    $targets=@([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($encoded)) -split [char]10)
 }
 try { $batch=@(Read-Snapshot $targets); foreach($part in $batch){[Console]::WriteLine($part)} }
 catch { [Console]::WriteLine('error|') }
 [Console]::WriteLine('done')
 [Console]::Out.Flush()
}while($Stream -and !$Probe -and !$NamesOnly)
$request.Pop()
