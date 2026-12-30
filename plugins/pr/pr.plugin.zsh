# pull requests with GitHub's gh: prs, prnew, prco <number>, prv, prd, prck, prmine, prtodo
alias prs='gh pr list' prnew='gh pr create --fill' prco='gh pr checkout' prv='gh pr view --web' prd='gh pr diff'
alias prck='gh pr checks --watch' prmine='gh pr list --author @me' prtodo='gh search prs --review-requested=@me --state=open'
alias prready='gh pr ready' prdraft='gh pr create --fill --draft'
